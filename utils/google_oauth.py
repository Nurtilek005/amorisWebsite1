from authlib.integrations.starlette_client import OAuth
from starlette.config import Config

from fastapi import Cookie, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from jose import jwt, JWTError


from auth.auth import GOOGLE_CLIENT_ID
from models import User
from database import get_db
from google.oauth2 import id_token
from google.auth.transport import requests
import os

config = Config(".env")
oauth = OAuth(config)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
oauth.register(
    name='google',
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)
# ✅ Авторизация пользователя: приоритет — Google OAuth, затем JWT токен
async def get_current_user(
    request: Request,
    access_token: str = Cookie(default=None),
    google_token: str = Cookie(default=None),
    db: Session = Depends(get_db)
) -> User:
    # ✅ 1. Если есть Google-токен — проверяем его первым
    if google_token:
        try:
            idinfo = id_token.verify_oauth2_token(
                google_token,
                requests.Request(),
                GOOGLE_CLIENT_ID
            )
            email = idinfo.get("email")
            if not email:
                raise HTTPException(status_code=401, detail="Google токен не содержит email")

            user = db.query(User).filter_by(email=email).first()
            if not user:
                raise HTTPException(status_code=404, detail="Пользователь не найден по Google email")

            return user
        except Exception as e:
            print("❌ Ошибка Google OAuth:", e)

    # ✅ 2. Проверяем JWT-токен из cookie или заголовка Authorization
    token = access_token
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    if token:
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            user_id = payload.get("sub")
            if not user_id:
                raise HTTPException(status_code=401, detail="Некорректный токен: отсутствует user_id")

            user = db.query(User).filter_by(user_id=user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="Пользователь не найден по токену")

            return user
        except JWTError as e:
            print("❌ JWT ошибка:", e)

    # ❌ 3. Нет подходящих токенов — отказ
    raise HTTPException(status_code=403, detail="Требуется авторизация")


