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







# 📝 Обновление общей анкеты пары (только для подтверждённых партнёров)
@router.post("/partner/profile/update")
def update_partner_profile(data: PartnerProfileUpdate, db: Session = Depends(get_db)):
    record = db.query(UserPartner).filter(
        ((UserPartner.user_id == data.user_id and UserPartner.partner_id == data.partner_id) |
         (UserPartner.partner_id == data.user_id and UserPartner.user_id == data.partner_id)) &
        (UserPartner.status == "accepted")
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Связь не подтверждена")

    # Обновление только переданных полей
    for field, value in data.dict(exclude_unset=True).items():
        setattr(record, field, value)

    db.commit()
    return {"detail": "Общая анкета пары обновлена"}



# 📄 Получение общей анкеты пары (если есть подтверждённое партнёрство)
@router.get("/partner/profile/shared", response_model=PartnerProfileResponse)
def get_shared_partner_profile(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    record = db.query(UserPartner).filter(
        ((UserPartner.user_id == user_id) | (UserPartner.partner_id == user_id)) &
        (UserPartner.status == "accepted")
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Общая анкета не найдена")

    return record