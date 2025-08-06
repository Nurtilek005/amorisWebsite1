import os
from jose import jwt, JWTError
from models import Task
from fastapi import APIRouter, Depends, UploadFile, File, Form, Cookie
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from fastapi import Body
from database import SessionLocal, get_db
from models import User, EmailConfirmation, UserProfile
from schemas import RegisterUser, LoginUser, ResetPassword, EmailRequest, UsernameCheck, ProfileCreate, \
    PartnerProfileUpdate, PartnerProfileResponse, PartnerRequestAction, PartnerRequestCreate, TaskCreate, \
    TaskStatusUpdate, PartnerRemoveRequest, UsernameUpdate
from passlib.hash import bcrypt
import uuid
from utils.email_utils import send_confirmation_code, send_partner_invite_email
from fastapi import APIRouter, Depends
from datetime import datetime, timedelta
from fastapi import HTTPException
from models import User, UserPartner
from starlette.requests import Request
from collections import defaultdict
from time import time
from fastapi import Request
from schemas import UserInfoResponse
from google.oauth2 import id_token
from google.auth.transport import requests
router = APIRouter()
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")  # желательно через os.getenv(...)
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60 * 24  # 24 часа
# Загружаем Google Client ID из переменных окружения
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
print(f"GOOGLE_CLIENT_ID: {GOOGLE_CLIENT_ID}")
if not GOOGLE_CLIENT_ID:
    raise RuntimeError("GOOGLE_CLIENT_ID не установлен в переменных окружения")
router = APIRouter()

login_attempts = defaultdict(list)

def rate_limit(ip: str, max_attempts=10, interval_sec=300):
    now = time()
    login_attempts[ip] = [ts for ts in login_attempts[ip] if now - ts < interval_sec]
    if len(login_attempts[ip]) >= max_attempts:
        raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуйте позже.")
    login_attempts[ip].append(now)

def verify_google_id_token(token: str, expected_email: str):
    try:
        idinfo = id_token.verify_oauth2_token(token, requests.Request(), GOOGLE_CLIENT_ID)
        if idinfo["email"] != expected_email:
            raise HTTPException(status_code=401, detail="Email в токене не совпадает")
        return idinfo
    except Exception:
        raise HTTPException(status_code=401, detail="Недействительный Google ID токен")
# 🚪 Выход из аккаунта, удаляет access_token из cookie
@router.post("/logout")
def logout():
    response = JSONResponse(content={"message": "Вы вышли"})
    response.delete_cookie("access_token")
    return response

# 📝 Регистрация нового пользователя (local / google)
@router.post("/register")
def register(
    data: RegisterUser,
    db: Session = Depends(get_db),
    google_token: str | None = Cookie(default=None),
    request: Request = None
):
    ip = request.client.host
    rate_limit(ip)  # ⛔️ Блокировка по IP-частоте
    print(f"🚀 Регистрация через {data.login_provider}: {data.email}")

    if data.login_provider not in {"local", "google"}:
        raise HTTPException(status_code=400, detail="Неподдерживаемый login_provider")

    if db.query(User).filter_by(email=data.email).first():
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    if db.query(User).filter_by(username=data.username).first():
        raise HTTPException(status_code=400, detail="Имя пользователя уже занято")

    if data.login_provider == "local":
        if not data.password:
            raise HTTPException(status_code=400, detail="Пароль обязателен")
        if not data.code:
            raise HTTPException(status_code=400, detail="Код подтверждения обязателен")

        record = db.query(EmailConfirmation).filter_by(email=data.email).first()
        if not record:
            raise HTTPException(status_code=404, detail="Код подтверждения не найден")
        if record.code != data.code:
            raise HTTPException(status_code=400, detail="Неверный код подтверждения")
        if datetime.utcnow() > record.expires_at:
            raise HTTPException(status_code=400, detail="Срок действия кода истёк")

        record.is_verified = True
        db.commit()

    if data.login_provider == "google":
        if not google_token:
            raise HTTPException(status_code=400, detail="Отсутствует токен Google")
        verify_google_id_token(google_token, data.email)

    new_user = User(
        user_id=str(uuid.uuid4()),
        username=data.username,
        email=data.email,
        first_name=data.first_name,
        surname=data.surname,
        login_provider=data.login_provider,
        registered_at=datetime.utcnow()
    )

    if data.login_provider == "local":
        new_user.password = bcrypt.hash(data.password)

    try:
        db.add(new_user)
        db.commit()

        payload = {
            "sub": new_user.user_id,
            "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRATION_MINUTES)
        }
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

        response = JSONResponse(content={
            "message": "Регистрация успешна",
            "user_id": new_user.user_id,
            "username": new_user.username,
            "email": new_user.email,
            "first_name": new_user.first_name
        })
        response.set_cookie(
            key="access_token",
            value=token,
            httponly=True,
            secure=False,  # ➕ заменить на True на проде
            samesite="Lax",
            max_age=60 * 60 * 24
        )
        return response

    except Exception as e:
        db.rollback()
        print("❌ Ошибка при регистрации:", e)
        raise HTTPException(status_code=500, detail="Ошибка при сохранении пользователя: " + str(e))


# 🔐 Вход в систему (local или через Google OAuth)
@router.post("/login")
def login(
    data: LoginUser,
    db: Session = Depends(get_db),
    google_token: str | None = Cookie(default=None),
    request: Request = None
):
    ip = request.client.host
    rate_limit(ip)  # ⛔️ Блокировка по IP-частоте
    print("🔐 Вход:", data.login)

    user = db.query(User).filter(
        (User.username == data.login) | (User.email == data.login)
    ).first()

    invalid_credentials_error = HTTPException(status_code=401, detail="Неверный логин или пароль")

    if not user:
        raise invalid_credentials_error

    if user.login_provider == "google":
        if not google_token:
            raise HTTPException(status_code=403, detail="Требуется вход через Google")
        verify_google_id_token(google_token, user.email)

    else:
        if google_token:
            raise HTTPException(status_code=403, detail="Учётная запись создана вручную. Используйте логин и пароль.")
        if not data.password or not bcrypt.verify(data.password, user.password):
            raise invalid_credentials_error

    payload = {
        "sub": user.user_id,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRATION_MINUTES)
    }
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    response = JSONResponse(content={
        "message": "Вход выполнен" if user.login_provider == "local" else "Вход через Google выполнен",
        "user_id": user.user_id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name
    })
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,  # ➕ заменить на True на проде
        samesite="Lax",
        max_age=60 * 60 * 24
    )
    return response

# 👤 Получение данных текущего пользователя по access_token из cookie
@router.get("/whoami")
def whoami(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    print("🔑 Токен:", token)
    if not token:
        raise HTTPException(status_code=401, detail="Токен не найден")

    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Невалидный токен")

        user = db.query(User).filter_by(user_id=user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        return {
            "user_id": user.user_id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name
        }

    except JWTError as e:
        raise HTTPException(status_code=401, detail="Ошибка верификации токена")

# ✅ Запрос на сброс пароля
# 🔁 Запрос на восстановление пароля: генерирует и отправляет код на email
@router.post("/forgot-password")
def forgot_password(data: EmailRequest, db: Session = Depends(get_db)):
    email = data.email

    # ✅ Проверка: email должен существовать в таблице пользователей
    user = db.query(User).filter_by(email=email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь с таким email не найден")

    # Генерация кода
    code = str(uuid.uuid4())[:6]
    now = datetime.utcnow()

    # Обновление или добавление записи в таблицу подтверждений
    record = db.query(EmailConfirmation).filter_by(email=email).first()

    if record:
        record.code = code
        record.expires_at = now + timedelta(minutes=5)  # ⏳ 5 минут
        record.is_verified = False
    else:
        db.add(EmailConfirmation(
            email=email,
            code=code,
            expires_at=now + timedelta(minutes=5),  # ⏳ 5 минут
            created_at=now
        ))

    db.commit()

    # Отправка кода на email
    try:
        send_confirmation_code(email, code)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Не удалось отправить письмо: " + str(e))

    return {"detail": "Код отправлен"}


# 🔒 Сброс пароля после подтверждения email
@router.post("/reset-password")
def reset_password(data: ResetPassword, db: Session = Depends(get_db)):
    record = db.query(EmailConfirmation).filter_by(email=data.email).first()
    if not record or record.is_verified != "true":
        raise HTTPException(status_code=400, detail="Сначала подтвердите email")

    user = db.query(User).filter_by(email=data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    user.password = bcrypt.hash(data.new_password)
    db.commit()
    return {"detail": "Пароль обновлён"}


# Проверка пользователя
# 🔎 Проверка доступности username
@router.post("/check-user")
def check_user(data: UsernameCheck, db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=data.username).first():
        raise HTTPException(status_code=400, detail="Имя пользователя уже занято")
    return {"detail": "ОК"}

# Проверка email
# 🔎 Проверка наличия пользователя по email
@router.post("/check-email")
def check_email(data: EmailRequest, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=data.email).first():
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")
    return {"detail": "ОК"}


# Регистр с помошью гугла
# ✅ Завершение регистрации через Google: установка username
@router.post("/complete-google-registration")
def complete_google_registration(
    username: str = Form(...),
    db: Session = Depends(get_db),
    request: Request = None
):
    email = request.cookies.get("temp_email")
    if not email:
        raise HTTPException(status_code=400, detail="Email не найден")

    user = db.query(User).filter_by(email=email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.username:
        raise HTTPException(status_code=400, detail="Имя пользователя уже указано")

    # Проверка уникальности
    if db.query(User).filter_by(username=username).first():
        raise HTTPException(status_code=400, detail="Имя пользователя занято")

    user.username = username
    db.commit()
    return {"detail": "Регистрация завершена", "user_id": user.user_id}

# Возврашяет информацию для регистрации с помошью гугла
# 📩 Возврашяет информацию для регистрации с помощью Google (по email)
@router.post("/user/by-email", response_model=UserInfoResponse)
def get_user_by_email(data: EmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=data.email).first()

    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    return {
        "username": user.username,
        "first_name": user.first_name,
        "surname": user.surname
    }


# 🧪 Вспомогательная проверка: существует ли пользователь по email
@router.post("/api/check_user_exists")
def check_user_exists(data: dict, db: Session = Depends(get_db)):
    email = data.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Email обязателен")

    user = db.query(User).filter_by(email=email).first()
    return {"exists": bool(user)}
