from fastapi import APIRouter, Form, Depends
from sqlalchemy.orm import Session
from fastapi import Request
from models import User
from schemas import EmailRequest, CodeVerification
from utils.email_utils import send_confirmation_code
from database import SessionLocal, get_db
from models import EmailConfirmation
from datetime import datetime, timedelta
from fastapi import Request

import uuid
from fastapi import HTTPException, status
from starlette.requests import Request
from collections import defaultdict
from time import time
from fastapi import Request

router = APIRouter()


email_attempts = defaultdict(list)

# / лимит запросов
def rate_limit_email_ip(ip: str, max_attempts=10, interval_sec=300):
    now = time()
    email_attempts[ip] = [ts for ts in email_attempts[ip] if now - ts < interval_sec]
    if len(email_attempts[ip]) >= max_attempts:
        raise HTTPException(status_code=429, detail="Слишком много запросов с вашего IP")
    email_attempts[ip].append(now)

# 📩 Отправка кода подтверждения на email
@router.post("/send-code")
def send_code(data: EmailRequest, db: Session = Depends(get_db)):

    email = data.email

    # 🔥 Проверка: email уже зарегистрирован
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Этот email уже зарегистрирован"
        )

    # Генерация кода
    code = str(uuid.uuid4())[:6]
    now = datetime.utcnow()

    record = db.query(EmailConfirmation).filter_by(email=email).first()

    if record:
        # Блокировка: 5+ попыток за последние 30 минут
        if record.attempts >= 5 and (now - record.created_at) < timedelta(minutes=30):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Превышен лимит отправок. Попробуйте через 30 минут."
            )

        # Блокировка: меньше 30 секунд с последней отправки
        if record.last_sent_at and (now - record.last_sent_at) < timedelta(seconds=30):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Пожалуйста, подождите перед следующей отправкой."
            )

        # Сброс attempts если прошло 30 минут
        if (now - record.created_at) >= timedelta(minutes=30):
            record.attempts = 0
            record.created_at = now

        # Обновление записи
        record.code = code
        record.expires_at = now + timedelta(minutes=10)
        record.last_sent_at = now
        record.attempts += 1
        record.is_verified = False
    else:
        # Создание новой записи
        new = EmailConfirmation(
            email=email,
            code=code,
            expires_at=now + timedelta(minutes=10),
            created_at=now,
            last_sent_at=now,
            attempts=1
        )
        db.add(new)

    db.commit()

    # Отправка кода
    send_confirmation_code(email, code)

    return {"detail": "Код отправлен"}

# ✅ Подтверждение email с помощью ранее высланного кода
@router.post("/confirm/verify")
def verify_code(data: CodeVerification, db: Session = Depends(get_db)):
    email = data.email
    code = data.code

    record = db.query(EmailConfirmation).filter_by(email=email).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Код не найден"
        )

    if record.code != code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный код"
        )

    if datetime.utcnow() > record.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Срок действия кода истёк"
        )

    if record.is_verified == True :
        # Это не ошибка, но логичнее явно вернуть статус OK
        return {"detail": "Уже подтверждено"}

    # ✅ Всё в порядке — подтверждаем
    record.is_verified = True
    record.attempts = 0
    db.commit()

    return {"detail": "Почта подтверждена"}
