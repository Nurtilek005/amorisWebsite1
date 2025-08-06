import os
from jose import jwt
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





#  Получить список всех стран (без повторений), отсортированных по алфавиту
@router.get("/api/countries")
def get_all_countries(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT DISTINCT country FROM city ORDER BY country")).fetchall()
    countries = [row[0] for row in result]
    return countries

# Получить города по выбранной стране, отсортированные по алфавиту
@router.get("/api/cities")
def get_cities_by_country(country: str, db: Session = Depends(get_db)):
    result = db.execute(
        text("SELECT city FROM city WHERE country = :country ORDER BY city"),
        {"country": country}
    ).fetchall()
    cities = [row[0] for row in result]
    return cities

# Поиск стран по префиксу (автодополнение в поле страны)
@router.get("/api/search-countries")
def search_countries(q: str = Query("", min_length=0), db: Session = Depends(get_db)):
    q_param = f"{q}%" if q else "%"
    query = """
        SELECT DISTINCT country 
        FROM city 
        WHERE country ILIKE :q 
        ORDER BY country
    """
    if q:
        query += " LIMIT 50"  # только если что-то ввели — ограничиваем

    result = db.execute(text(query), {"q": q_param}).fetchall()
    return [row[0] for row in result]


# Поиск городов по стране и префиксу (автодополнение в поле города)
@router.get("/api/search-cities")
def search_cities(
    country: str = Query(..., min_length=1),
    q: str = Query("", min_length=0),
    db: Session = Depends(get_db)
):
    q_param = f"{q}%" if q else "%"
    params = {"q": q_param, "country": country}

    query = """
        SELECT DISTINCT city 
        FROM city 
        WHERE country = :country AND city ILIKE :q 
        ORDER BY city
    """
    if q:
        query += " LIMIT 50"

    result = db.execute(text(query), params).fetchall()
    return [row[0] for row in result]
