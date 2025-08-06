import os

from schemas import FriendRequestCreate, FriendRequestRespond, MessageCreate, MessageRead
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from jose import jwt, JWTError
from fastapi import Request
from models import User, FriendRequest, Friendship, Message
from database import get_db

router = APIRouter(prefix="/friends", tags=["friends"])

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
def get_current_user_id(request: Request) -> str:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Необходима авторизация")
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Невалидный токен")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Ошибка авторизации")

# Отправка запроса в друзья
@router.post("/request")
def send_friend_request(
    data: FriendRequestCreate,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    if data.receiver_id == user_id:
        raise HTTPException(status_code=400, detail="Нельзя добавить себя")

    existing = db.query(FriendRequest).filter_by(
        sender_id=user_id,
        receiver_id=data.receiver_id,
        status="pending"
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Запрос уже отправлен")

    friend_request = FriendRequest(
        sender_id=user_id,
        receiver_id=data.receiver_id,
        status="pending"
    )
    db.add(friend_request)
    db.commit()
    return {"message": "Запрос в друзья отправлен"}

# Принятие или отклонение заявки в друзья
@router.post("/respond")
def respond_to_friend_request(
    data: FriendRequestRespond,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    fr = db.query(FriendRequest).filter_by(id=data.request_id, receiver_id=user_id).first()
    if not fr or fr.status != "pending":
        raise HTTPException(status_code=404, detail="Запрос не найден")

    if data.action == "accept":
        db.add_all([
            Friendship(user_id=fr.sender_id, friend_id=fr.receiver_id),
            Friendship(user_id=fr.receiver_id, friend_id=fr.sender_id)
        ])
        fr.status = "accepted"
    else:
        fr.status = "rejected"

    db.commit()
    return {"message": f"Запрос {data.action}"}

# Получение списка друзей пользователя
@router.get("/list")
def get_friends(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    rows = db.query(Friendship).filter_by(user_id=user_id).all()
    return [{"friend_id": row.friend_id} for row in rows]


#  СООБЩЕНИЯ --

# ✉Отправка сообщения другу
@router.post("/messages/send")
def send_message(
    data: MessageCreate,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    friendship = db.query(Friendship).filter_by(user_id=user_id, friend_id=data.receiver_id).first()
    if not friendship:
        raise HTTPException(status_code=403, detail="Вы не друзья")

    msg = Message(
        sender_id=user_id,
        receiver_id=data.receiver_id,
        content=data.content
    )
    db.add(msg)
    db.commit()
    return {"message": "Сообщение отправлено"}

# Получение чата с указанным другом
@router.get("/messages/{friend_id}")
def get_chat(
    friend_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    friendship = db.query(Friendship).filter_by(user_id=user_id, friend_id=friend_id).first()
    if not friendship:
        raise HTTPException(status_code=403, detail="Вы не друзья")

    messages = db.query(Message).filter(
        ((Message.sender_id == user_id) & (Message.receiver_id == friend_id)) |
        ((Message.sender_id == friend_id) & (Message.receiver_id == user_id))
    ).order_by(Message.created_at.asc()).all()

    return [
        {
            "id": m.id,
            "from": m.sender_id,
            "to": m.receiver_id,
            "text": m.content,
            "is_read": m.is_read,
            "created_at": m.created_at
        } for m in messages
    ]

#  Отметить сообщение как прочитанное
@router.post("/messages/read")
def mark_as_read(
    data: MessageRead,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    msg = db.query(Message).filter_by(id=data.message_id, receiver_id=user_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Сообщение не найдено")

    msg.is_read = True
    db.commit()
    return {"message": "Отмечено как прочитано"}

# Получить список непрочитанных сообщений (по отправителю)
@router.get("/unread-messages")
def get_unread_messages(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    subq = (
        db.query(Message.sender_id, func.count(Message.id).label("count"))
        .filter(Message.receiver_id == user_id, Message.is_read == False)
        .group_by(Message.sender_id)
        .subquery()
    )

    results = (
        db.query(User.user_id, User.username, subq.c.count)
        .join(subq, subq.c.sender_id == User.user_id)
        .all()
    )

    return [
        {
            "from_user_id": uid,
            "from_username": uname,
            "count": count
        } for uid, uname, count in results
    ]

# Получение всех активных диалогов пользователя (для списка чатов)
@router.get("/dialogs")
def get_dialogs(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    friends = db.query(Friendship).filter_by(user_id=user_id).all()
    if not friends:
        return []

    friend_ids = [f.friend_id for f in friends]
    users = db.query(User).filter(User.user_id.in_(friend_ids)).all()

    return [
        {
            "friend_id": user.user_id,
            "friend_username": user.username,
            "avatar_url": getattr(user, "avatar_url", None)
        }
        for user in users
    ]
