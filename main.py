import logging
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

# Роуты
from auth.auth import router as auth_router
from auth.confirm import router as confirm_router
from country.country_routs import router as country_router
from friend.auth_friend import router as friend_router
from friend.find_friend import router as find_router
from partner.partner_routes import router as partner_router
from partner_anket.partner_anket import router as partner_anket_router
from profile.profile_routes import router as profile_router
from tasks.tasks_routs import router as tasks_router

# Прочее
from database import engine, Base, SessionLocal
from models import User
from utils.google_oauth import oauth

app = FastAPI()

# Инициализация базы
Base.metadata.create_all(bind=engine)

# Middleware
app.add_middleware(SessionMiddleware, secret_key="SOME_RANDOM_SECRET")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Статика и шаблоны
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Подключение всех роутеров
app.include_router(auth_router)
app.include_router(confirm_router)
app.include_router(country_router)
app.include_router(friend_router)
app.include_router(find_router)
app.include_router(partner_router)
app.include_router(partner_anket_router)
app.include_router(profile_router)
app.include_router(tasks_router)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ----------------- HTML-страницы -------------------
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("main_menu.html", {"request": request})

@app.get("/login.html", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/main_menu.html", response_class=HTMLResponse)
def main_menu(request: Request):
    return templates.TemplateResponse("main_menu.html", {"request": request})

@app.get("/profile.html", response_class=HTMLResponse)
def profile_page(request: Request):
    return templates.TemplateResponse("profile.html", {"request": request})

@app.get("/add_friend.html", response_class=HTMLResponse)
def add_friend_page(request: Request):
    return templates.TemplateResponse("add_friend.html", {"request": request})

@app.get("/partner.html", response_class=HTMLResponse)
def partner_page(request: Request):
    return templates.TemplateResponse("partner.html", {"request": request})

@app.get("/navbar.html", response_class=HTMLResponse)
def navbar_page(request: Request):
    return templates.TemplateResponse("navbar.html", {"request": request})

@app.get("/notification.html", response_class=HTMLResponse)
def notification_page(request: Request):
    return templates.TemplateResponse("notification.html", {"request": request})

@app.get("/complete_google_registration.html", response_class=HTMLResponse)
def complete_google_registration(request: Request):
    return templates.TemplateResponse("complete_google_registration.html", {"request": request})

@app.get("/complete_profile.html", response_class=HTMLResponse)
def complete_profile(request: Request):
    return templates.TemplateResponse("complete_profile.html", {"request": request})

@app.get("/chat.html", response_class=HTMLResponse)
def chat_page(request: Request):
    return templates.TemplateResponse("chat.html", {"request": request})

@app.get("/find_friend.html", response_class=HTMLResponse)
def find_friend_page(request: Request):
    return templates.TemplateResponse("find_friend.html", {"request": request})


# ----------------- Google OAuth -------------------
@app.get("/auth/google")
async def login_google(request: Request):
    redirect_uri = request.url_for("google_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)

@app.get("/auth/google/callback", name="google_callback")
async def google_callback(request: Request):
    try:
        token = await oauth.google.authorize_access_token(request)
        userinfo = await oauth.google.userinfo(token=token)
        logger.info(f"✅ Google вошел: {userinfo}")

        email = userinfo.get("email")
        if not email:
            raise ValueError("Email не получен от Google")

        response = RedirectResponse(url="/complete_google_registration.html")
        response.set_cookie(key="temp_email", value=email, httponly=False)
        response.set_cookie(key="google_token", value=token["id_token"], httponly=False, secure=True, samesite="Lax")
        return response
    except Exception as e:
        logger.exception("❌ Ошибка входа через Google")
        return HTMLResponse(content="Ошибка входа через Google", status_code=500)


# ----------------- Middleware -------------------
@app.middleware("http")
async def update_online_status(request: Request, call_next):
    user_id = request.headers.get("X-User-ID")
    if user_id:
        db = SessionLocal()
        user = db.query(User).filter_by(user_id=user_id).first()
        if user:
            user.is_online = True
            db.commit()
        db.close()
    return await call_next(request)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"📥 Запрос: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"📤 Ответ: {response.status_code} для {request.url}")
    return response
