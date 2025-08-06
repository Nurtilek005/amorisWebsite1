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





# 📝 Создание или обновление анкеты пользователя
@router.post("/profile")
def create_or_update_profile(
    data: ProfileCreate,
    current_user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter_by(user_id=current_user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    profile = db.query(UserProfile).filter_by(user_id=current_user_id).first()
    if not profile:
        profile = UserProfile(user_id=current_user_id)

    # Обновление данных
    profile.user_gender = data.user_gender
    profile.user_age = data.user_age
    profile.user_height = data.user_height
    profile.user_city = data.user_city
    profile.user_country = data.user_country
    profile.user_about_me = data.user_about_me

    db.add(profile)
    db.commit()
    db.refresh(profile)

    return {"detail": "Анкета сохранена"}

# 📄 Получение анкеты пользователя с данными профиля и логина
@router.get("/profile")
def get_profile(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter_by(user_id=user_id).first()
    user = db.query(User).filter_by(user_id=user_id).first()

    if not profile or not user:
        raise HTTPException(status_code=404, detail="Анкета не найдена")

    return ProfileResponse(
        user_id=profile.user_id,
        user_gender=profile.user_gender,
        user_age=profile.user_age,
        user_height=profile.user_height,
        user_city=profile.user_city,
        user_country=profile.user_country,
        user_about_me=profile.user_about_me,
        user_avatar=profile.user_avatar,
        username=user.username,
        last_username_change=user.last_username_change
    )


# 📤 Загрузка аватара пользователя (с проверкой расширения и удалением старого)
@router.post("/upload-avatar/")
async def upload_avatar(user_id: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}

    file_ext = file.filename.rsplit(".", 1)[-1].lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Недопустимый формат файла")

    upload_dir = "static/avatars"
    os.makedirs(upload_dir, exist_ok=True)

    filename = f"{user_id}_{uuid.uuid4().hex}.{file_ext}"
    filepath = os.path.abspath(os.path.join(upload_dir, filename))

    with open(filepath, "wb") as f:
        f.write(await file.read())

    avatar_url = f"/static/avatars/{filename}"

    profile = db.query(UserProfile).filter_by(user_id=user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Анкета не найдена")

    # Удаление старого файла
    old_avatar = profile.user_avatar
    if old_avatar and os.path.exists(old_avatar[1:]):
        os.remove(old_avatar[1:])

    profile.user_avatar = avatar_url
    db.commit()

    return {"avatar_url": avatar_url}

# ❌ Удаление аватара пользователя (с диска и из профиля)
@router.delete("/remove-avatar")
async def remove_avatar(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    user = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    # Удалить файл с диска (если существует)
    if user.user_avatar:
        avatar_path = user.user_avatar.lstrip("/")  # удалить начальный /
        if os.path.exists(avatar_path):
            os.remove(avatar_path)

    user.user_avatar = None
    db.commit()
    return {"message": "Аватар удалён"}
# ✏️ Обновление имени пользователя и сохранение времени последней смены
@router.post("/update-username")
def update_username(user_id: str = Body(...), new_username: str = Body(...), db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=new_username).first():
        raise HTTPException(status_code=400, detail="Имя уже занято")

    user = db.query(User).filter_by(user_id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    user.username = new_username
    user.last_username_change = datetime.utcnow()  # 🔁 вот здесь фиксируется время смены
    db.commit()

    return {"detail": "Имя пользователя обновлено"}