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



# 📨 Отправка задания (персонального или общего)
@router.post("/tasks/send")
def send_task(
    data: TaskCreate,
    sender_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    if data.type == "personal":
        task = Task(
            sender_id=data.sender_id,
            receiver_id=data.receiver_id,
            content=data.content,
            type="personal"
        )
    elif data.type == "shared":
        # Найдём связь
        link = db.query(UserPartner).filter(
            ((UserPartner.user_id == data.sender_id) | (UserPartner.partner_id == data.sender_id)) &
            (UserPartner.status == "accepted")
        ).first()
        if not link:
            raise HTTPException(status_code=400, detail="Связь не найдена")

        task = Task(
            sender_id=data.sender_id,
            pair_id=link.id,
            content=data.content,
            type="shared"
        )

    db.add(task)
    db.commit()

    # Уведомления (email + сайт)
    # email_utils.send_task_email(...)
    # db.add(Notification(...))

    return {"detail": "Задание отправлено"}


# 🔄 Обновление статуса выполнения задания
@router.post("/tasks/status")
def update_task_status(data: TaskStatusUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == data.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задание не найдено")

    if task.type == "personal":
        if data.user_id != task.receiver_id:
            raise HTTPException(status_code=403, detail="Недоступно")
        task.status = "done"
        db.commit()

        # Сообщение отправителю
        # db.add(Notification(...))

    elif task.type == "shared":
        link = db.query(UserPartner).filter_by(id=task.pair_id).first()
        if data.user_id == link.user_id:
            task.done_by_sender = True
        elif data.user_id == link.partner_id:
            task.done_by_receiver = True

        if task.done_by_sender and task.done_by_receiver:
            task.status = "done"
            # Оба получают уведомление: "Общее задание выполнено"

        db.commit()

    return {"detail": "Статус обновлён"}



# 📋 Получение всех заданий пользователя (персональные и общие)
@router.get("/tasks")
def get_user_tasks(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    personal = db.query(Task).filter_by(receiver_id=user_id, type="personal").all()

    shared_links = db.query(UserPartner).filter(
        (UserPartner.user_id == user_id) | (UserPartner.partner_id == user_id),
        UserPartner.status == "accepted"
    ).all()

    shared_ids = [link.id for link in shared_links]
    shared = db.query(Task).filter(Task.pair_id.in_(shared_ids), Task.type == "shared").all()

    return {
        "personal_tasks": personal,
        "shared_tasks": shared
    }




