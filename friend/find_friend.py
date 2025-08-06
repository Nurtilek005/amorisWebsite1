import os
from sqlalchemy import func
from database import get_db
from models import UserProfile, FriendRequest, City, Notification, Friendship
from fastapi import APIRouter, Depends, Query, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import cast, Date
from datetime import date, datetime
from jose import jwt, JWTError

from schemas import FriendRequestRespond

router = APIRouter(prefix="/find", tags=["find"])

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

def decode_jwt_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise
def get_current_user_id(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Не авторизован")
    try:
        user_data = decode_jwt_token(token)
        return user_data["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Невалидный токен")

# 🔍 Получение анкеты
# 🧭 Получение следующей анкеты с фильтрацией по полу, возрасту, стране, городу
@router.get("/next")
def get_next_profile(
    skip: int = 0,
    gender: str = Query(None),
    country: str = Query(None),
    city: str = Query(None),
    age_from: int = Query(18),
    age_to: int = Query(99),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    today = date.today()
    birthdate_to = today.replace(year=today.year - age_from)
    birthdate_from = today.replace(year=today.year - age_to - 1)

    query = db.query(UserProfile).filter(UserProfile.user_id != user_id)

    # Обработка пола
    if gender and gender.lower() not in ["", "любой", "any"]:
        query = query.filter(UserProfile.user_gender == gender)

    if country:
        query = query.filter(UserProfile.user_country == country)
    if city:
        query = query.filter(UserProfile.user_city == city)

    # Фильтрация по возрасту — только если user_age корректен
    query = query.filter(
        UserProfile.user_age != "",
        func.length(UserProfile.user_age) == 10,  # YYYY-MM-DD
        cast(UserProfile.user_age, Date) >= birthdate_from,
        cast(UserProfile.user_age, Date) <= birthdate_to
    )

    profile = query.offset(skip).limit(1).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Анкеты не найдены")

    try:
        birthdate = datetime.strptime(profile.user_age, "%Y-%m-%d").date()
        age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
    except Exception:
        age = "Неизвестно"

    return {
        "user_id": profile.user_id,
        "name": profile.user_name,
        "age": age,
        "hobby": profile.user_hobby,
        "city": profile.user_city,
        "country": profile.user_country,
        "gender": profile.user_gender,
        "avatar": profile.user_avatar or "/static/avatars/default.png"
    }


# Получение списка кандидатов по фильтрам (возраст, пол, страна)
@router.get("/candidates")
def get_candidates(
    age_min: int = Query(18),
    age_max: int = Query(100),
    country: str = Query(None),
    gender: str = Query(None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    today = date.today()
    birthdate_to = today.replace(year=today.year - age_min)
    birthdate_from = today.replace(year=today.year - age_max - 1)

    query = db.query(UserProfile).filter(UserProfile.user_id != user_id)

    query = query.filter(
        UserProfile.user_age != "",
        cast(UserProfile.user_age, Date) >= birthdate_from,
        cast(UserProfile.user_age, Date) <= birthdate_to
    )

    if country:
        query = query.filter(UserProfile.user_country == country)
    if gender:
        query = query.filter(UserProfile.user_gender == gender)

    result = []
    for p in query.all():
        try:
            birthdate = datetime.strptime(p.user_age, "%Y-%m-%d").date()
            age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
        except:
            age = "Неизвестно"

        result.append({
            "user_id": p.user_id,
            "name": p.user_name,
            "age": age,
            "avatar": p.user_avatar,
            "hobby": p.user_hobby,
            "city": p.user_city,
            "country": p.user_country,
            "gender": p.user_gender
        })
    return result

#  Отправка запроса на добавление в друзья (создание уведомления)
@router.post("/send-request/{target_user_id}")
def send_friend_request(
    target_user_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    if target_user_id == user_id:
        raise HTTPException(status_code=400, detail="Нельзя отправить запрос самому себе")

    exists = db.query(FriendRequest).filter_by(
        sender_id=user_id,
        receiver_id=target_user_id,
        status="pending"
    ).first()

    if exists:
        raise HTTPException(status_code=400, detail="Запрос уже отправлен")

    fr = FriendRequest(sender_id=user_id, receiver_id=target_user_id, status="pending")
    db.add(fr)

    notification = Notification(
        user_id=target_user_id,
        sender_id=user_id,
        type="friend_request",
        message="Пользователь хочет добавить вас в друзья."
    )
    db.add(notification)

    db.commit()
    return {"message": "Запрос отправлен и уведомление создано"}

# 🔍 Поиск стран по подстроке (autocomplete)
@router.get("/search-countries")
def search_countries(q: str = "", db: Session = Depends(get_db)):
    countries = (
        db.query(City.country)
        .filter(City.country.ilike(f"%{q}%"))
        .distinct()
        .limit(10)
        .all()
    )
    return [c[0] for c in countries]

# 🔍 Поиск городов по стране и подстроке (autocomplete)
@router.get("/search-cities")
def search_cities(q: str = "", country: str = Query(...), db: Session = Depends(get_db)):
    cities = (
        db.query(City.city)
        .filter(City.country == country)
        .filter(City.city.ilike(f"%{q}%"))
        .distinct()
        .limit(10)
        .all()
    )
    return [c[0] for c in cities]

# ✅ Принятие входящего запроса в друзья
@router.post("/accept-request")
def accept_request(
    data: FriendRequestRespond,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    request = db.query(FriendRequest).filter_by(
        sender_id=data.sender_id,
        receiver_id=user_id,
        status="pending"
    ).first()

    if not request:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    request.status = "accepted"

    # Добавляем в друзья (в обе стороны)
    friendship1 = Friendship(user_id=user_id, friend_id=data.sender_id)
    friendship2 = Friendship(user_id=data.sender_id, friend_id=user_id)
    db.add_all([friendship1, friendship2])

    db.commit()
    return {"message": "Вы стали друзьями"}

# ❌ Отклонение входящего запроса в друзья
@router.post("/reject-request")
def reject_request(
    data: FriendRequestRespond,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    request = db.query(FriendRequest).filter_by(
        sender_id=data.sender_id,
        receiver_id=user_id,
        status="pending"
    ).first()

    if not request:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    request.status = "rejected"
    db.commit()
    return {"message": "Запрос отклонён"}


# 🔔 Получение спискj IURYA UAYRUHJBNXZ YGAEGYUYgu kahuru shhjgu haeoiy du rjojahfug hkjhriaj kfnjh zrtkn jfhа всех уведомлений пользователяJKDKHJRKH JGRJH RGJ GHAKSJGHADB Jlk  fndjk ajrhihgyGRQ GUWDFJu4wvjdguyh uhgEJGHUH wbguehgkjabdhb a bfjhalksbgijae rhq lbrygjio rDYSJOJHvjubfh ehkdfshj  Jgurejbu BH HIUOLLLL UHpha8uyj gyao guyhjfhusyfojvoidauvjakrueygaorjsoieurraeb ahurygrrueoahir
@router.get("/notifications")
def get_notifications(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    notes = db.query(Notification).filter(Notification.user_id == user_id).order_by(Notification.created_at.desc()).all()
    return [{
        "id": n.id,
        "sender_id": n.sender_id,
        "message": n.message,
        "type": n.type,
        "created_at": n.created_at,
        "is_read": n.is_read
    } for n in notes]
