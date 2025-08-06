import os
from jose import jwt

from friend.auth_friend import get_current_user_id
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
from schemas import PartnerAddRequest
from schemas import ProfileResponse
from models import UserProfile
from schemas import PartnerSearchRequest, PartnerSearchResponse
from typing import List
from fastapi import Request
from schemas import UserInfoResponse
from google.oauth2 import id_token
from google.auth.transport import requests
router = APIRouter()


# ➕ Отправка заявки на добавление партнёра (v1)
@router.post("/partner/add")
def add_partner(data: PartnerAddRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(user_id=data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Вы не найдены")

    partner = db.query(User).filter_by(username=data.partner_username).first()
    if not partner:
        raise HTTPException(status_code=404, detail="Партнёр не найден")

    if partner.user_id == user.user_id:
        raise HTTPException(status_code=400, detail="Нельзя добавить себя как партнёра")

    # ✅ Проверка: у отправителя уже есть партнёр
    user_has_partner = db.query(UserPartner).filter(
        ((UserPartner.user_id == user.user_id) | (UserPartner.partner_id == user.user_id)) &
        (UserPartner.status == "accepted")
    ).first()
    if user_has_partner:
        raise HTTPException(status_code=400, detail="У вас уже есть партнёр")

    # ✅ Проверка: у выбранного партнёра уже есть партнёр
    partner_has_partner = db.query(UserPartner).filter(
        ((UserPartner.user_id == partner.user_id) | (UserPartner.partner_id == partner.user_id)) &
        (UserPartner.status == "accepted")
    ).first()
    if partner_has_partner:
        raise HTTPException(status_code=400, detail="У этого пользователя уже есть партнёр")

    # Проверка на существующую заявку
    existing = db.query(UserPartner).filter_by(user_id=user.user_id, partner_id=partner.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Заявка уже существует")

    # Создаём новую запись
    new_link = UserPartner(user_id=user.user_id, partner_id=partner.user_id, status="pending")
    db.add(new_link)
    db.commit()

    return {"detail": f"Запрос партнёрства для {partner.username} отправлен"}

# 📤 Отправка партнёрской заявки (v2 с email и повторной отправкой)
@router.post("/partner/request")
def send_partner_request(data: PartnerRequestCreate, db: Session = Depends(get_db)):
    sender = db.query(User).filter_by(user_id=data.sender_id).first()
    partner = db.query(User).filter_by(username=data.partner_username).first()

    if not sender or not partner:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if partner.user_id == sender.user_id:
        raise HTTPException(status_code=400, detail="Нельзя добавить себя")

    # ✅ Проверка: у отправителя уже есть активный партнёр
    existing_partner = db.query(UserPartner).filter(
        ((UserPartner.user_id == sender.user_id) | (UserPartner.partner_id == sender.user_id)) &
        (UserPartner.status == "accepted")
    ).first()
    if existing_partner:
        raise HTTPException(status_code=400, detail="У вас уже есть партнёр")

    # ✅ Проверка: у выбранного партнёра уже есть активный партнёр
    partner_existing = db.query(UserPartner).filter(
        ((UserPartner.user_id == partner.user_id) | (UserPartner.partner_id == partner.user_id)) &
        (UserPartner.status == "accepted")
    ).first()
    if partner_existing:
        raise HTTPException(status_code=400, detail="У этого пользователя уже есть партнёр")

    # ✅ Проверка: уже есть заявка между этими пользователями (в любом порядке)
    existing_request = db.query(UserPartner).filter(
        ((UserPartner.user_id == sender.user_id) & (UserPartner.partner_id == partner.user_id)) |
        ((UserPartner.user_id == partner.user_id) & (UserPartner.partner_id == sender.user_id))
    ).first()

    if existing_request:
        if existing_request.status == "accepted":
            raise HTTPException(status_code=400, detail="Вы уже партнёры")
        elif existing_request.status == "pending":
            raise HTTPException(status_code=400, detail="Заявка уже отправлена")
        elif existing_request.status == "rejected":
            existing_request.status = "pending"
            db.commit()
            if partner.email and "@" in partner.email:
                print(f"📧 Повторная отправка заявки: {partner.email} ({partner.username})")
                send_partner_invite_email(partner.email, sender.username)
            else:
                print(f"⚠️ Email некорректен или отсутствует: {partner.email}")
            return {"detail": "Заявка повторно отправлена"}

    # ✅ Новый запрос
    new_link = UserPartner(user_id=sender.user_id, partner_id=partner.user_id, status="pending")
    db.add(new_link)
    db.commit()

    if partner.email and "@" in partner.email:
        print(f"📧 Отправка на email: {partner.email}, получатель: {partner.username}")
        send_partner_invite_email(partner.email, sender.username)
    else:
        print(f"⚠️ Email некорректен или отсутствует: {partner.email}")

    return {"detail": "Заявка отправлена"}


# 📥 Получение входящих заявок на партнёрство
@router.get("/partner/requests")
def get_incoming_requests(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    # Найти все заявки, где текущий пользователь — принимающая сторона
    requests = db.query(UserPartner).filter_by(partner_id=user_id, status="pending").all()

    results = []
    for r in requests:
        sender = db.query(User).filter_by(user_id=r.user_id).first()
        if sender:
            results.append({
                "id": r.id,
                "from_user_id": sender.user_id,
                "from_username": sender.username,
                "message": f"{sender.username} хочет стать вашим партнёром",
                "action_buttons": True
            })
    return results


# принять или отклонить
@router.post("/partner/request/act")
def handle_partner_request(data: PartnerRequestAction, db: Session = Depends(get_db)):
    record = db.query(UserPartner).filter_by(id=data.request_id).first()

    if not record or record.status != "pending":
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    if data.action == "accept":
        record.status = "accepted"
    elif data.action == "reject":
        record.status = "rejected"
    else:
        raise HTTPException(status_code=400, detail="Неверное действие")

    db.commit()
    return {"detail": f"Заявка {data.action}"}


# 📊 Проверка статуса партнёрства (есть ли партнёр)
@router.get("/partner/status")
def check_partner_status(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    record = db.query(UserPartner).filter(
        ((UserPartner.user_id == user_id) | (UserPartner.partner_id == user_id)) &
        (UserPartner.status == "accepted")
    ).first()

    if record:
        partner_id = record.partner_id if record.user_id == user_id else record.user_id
        partner = db.query(User).filter_by(user_id=partner_id).first()

        return {
            "has_partner": True,
            "partner_id": partner.user_id,
            "partner_username": partner.username
        }

    return {"has_partner": False}

# ❌ Удаление партнёра и всех связанных заданий
@router.delete("/partner/remove")
def remove_partner(data: PartnerRemoveRequest, db: Session = Depends(get_db)):
    user_id = data.user_id

    # Найти связь партнёрства
    record = db.query(UserPartner).filter(
        ((UserPartner.user_id == user_id) | (UserPartner.partner_id == user_id)) &
        (UserPartner.status == "accepted")
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Активная связь не найдена")

    partner_id = record.partner_id if record.user_id == user_id else record.user_id

    # Удалить персональные задания между пользователями
    db.query(Task).filter(
        ((Task.sender_id == user_id) & (Task.receiver_id == partner_id)) |
        ((Task.sender_id == partner_id) & (Task.receiver_id == user_id))
    ).delete(synchronize_session=False)

    # Удалить общие задания по pair_id
    db.query(Task).filter(Task.pair_id == record.id).delete(synchronize_session=False)

    # Удалить саму связь партнёрства
    db.delete(record)
    db.commit()

    return {"detail": "Партнёр и все связанные задания удалены"}


# 📘 Получение анкеты партнёра (сводка)
@router.get("/partner/summary")
def get_partner_summary(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    # Находим связь с партнёром
    record = db.query(UserPartner).filter(
        ((UserPartner.user_id == user_id) | (UserPartner.partner_id == user_id)) &
        (UserPartner.status == "accepted")
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Партнёр не найден")

    partner_id = record.partner_id if record.user_id == user_id else record.user_id

    user = db.query(User).filter_by(user_id=partner_id).first()
    profile = db.query(UserProfile).filter_by(user_id=partner_id).first()

    if not user or not profile:
        raise HTTPException(status_code=404, detail="Анкета партнёра не найдена")

    return {
        "partner_id": user.user_id,
        "username": user.username,
        "user_age": profile.user_age,
        "user_city": profile.user_city,
        "user_country": profile.user_country,
        "user_purpose": profile.user_purpose,
        "user_avatar": profile.user_avatar
    }

# 🔎 Поиск пользователей по username (autocomplete)
def search_partners(data: PartnerSearchRequest, db: Session = Depends(get_db)):
    query_text = data.query.strip().lower()

    # Поиск по началу имени (регистронезависимый)
    results = db.query(User).filter(
        User.username.ilike(f"{query_text}%")
    ).limit(20).all()

    return [{"user_id": user.user_id, "username": user.username} for user in results]





