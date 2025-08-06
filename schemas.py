from datetime import date
from pydantic import BaseModel, EmailStr, constr, model_validator
from typing import Optional
from datetime import datetime
from typing import Literal
# Регистрация
class RegisterUser(BaseModel):
    first_name: constr(min_length=1)
    surname: constr(min_length=1)
    username: constr(min_length=1)
    email: EmailStr
    password: Optional[constr(min_length=6)] = None
    code: Optional[constr(min_length=6, max_length=6)] = None
    login_provider: str  # "local" или "google"

    @model_validator(mode="after")
    def validate_fields(self):
        if self.login_provider == "local":
            if not self.password:
                raise ValueError("Пароль обязателен для локальной регистрации")
            if not self.code:
                raise ValueError("Код подтверждения обязателен для локальной регистрации")
        elif self.login_provider != "google":
            raise ValueError("Неподдерживаемый login_provider")
        return self

class UsernameCheck(BaseModel):
    username: constr(min_length=1)

class ProfileCreate(BaseModel):
    user_gender: Optional[str] = None
    user_age: Optional[str] = None
    user_height: Optional[str] = None
    user_city: Optional[str] = None
    user_country: Optional[str] = None
    user_about_me: Optional[str] = None
    user_avatar: Optional[str] = None



# get profile
class ProfileResponse(BaseModel):
    user_id: str
    user_gender: Optional[str]
    user_age: Optional[str]
    user_height: Optional[str]
    user_city: Optional[str]
    user_country: Optional[str]
    user_about_me: Optional[str]
    user_avatar: Optional[str]

    username: Optional[str]                      # ← добавлено
    last_username_change: Optional[datetime]     # ← добавлено

    class Config:
        orm_mode = True

class PartnerProfileUpdate(BaseModel):
    partner_id: str

    together_since: Optional[date] = None
    important_date_desc: Optional[str] = None
    have_children: Optional[bool] = None
    love_language: Optional[str] = None
    important_reminders: Optional[str] = None
    traditions: Optional[str] = None
    important_places: Optional[str] = None
    shared_dream: Optional[str] = None
    goals_year: Optional[str] = None
    custom_reminders: Optional[str] = None
    wants_recommendations: Optional[bool] = None



class PartnerProfileResponse(PartnerProfileUpdate):
    pass

class Config:
        orm_mode = True

# Вход
class LoginUser(BaseModel):
    login: str      # username или email
    password: Optional[str] = None
    login_provider: str  # "google" или "email"

class CodeVerification(BaseModel):
    email: EmailStr
    code: str

class EmailRequest(BaseModel):
    email: EmailStr

# Подтверждение Email
class EmailCodeRequest(BaseModel):
    email: EmailStr

class EmailCodeVerify(BaseModel):
    email: EmailStr
    code: str

# Сброс пароля
class ResetPassword(BaseModel):
    email: EmailStr
    new_password: constr(min_length=6)

class PartnerAddRequest(BaseModel):
    partner_username: str  # Только кого хотим добавить


class PartnerSearchResponse(BaseModel):
    user_id: str
    username: str
class PartnerSearchRequest(BaseModel):
    query: str
class PartnerRequestCreate(BaseModel):
    partner_username: str


class PartnerRequestAction(BaseModel):
    request_id: int
    action: str  # "accept" или "reject"
class TaskCreate(BaseModel):
    content: str
    type: str  # 'personal' или 'shared'
    receiver_id: Optional[str] = None  # если персональное


class TaskStatusUpdate(BaseModel):
    task_id: int

class PartnerRemoveRequest(BaseModel):
    pass  # user_id теперь получаем из get_current_user()

class UserInfoResponse(BaseModel):
        username: Optional[str]
        first_name: Optional[str]
        surname: Optional[str]
class UsernameUpdate(BaseModel):
    new_username: str

class FriendRequestCreate(BaseModel):
    receiver_id: str  # user_id

class FriendRequestRespond(BaseModel):
    request_id: int
    action: Literal["accept", "reject"]


# --- СООБЩЕНИЯ ---

class MessageCreate(BaseModel):
    receiver_id: str
    content: str

class MessageRead(BaseModel):
    message_id: int

class PublicProfile(BaseModel):
    user_id: str
    username: Optional[str]
    user_gender: Optional[str]
    user_age: Optional[str]
    user_height: Optional[str]
    user_city: Optional[str]
    user_country: Optional[str]
    user_about_me: Optional[str]
    user_avatar: Optional[str]

    class Config:
        orm_mode = True

class ProfileFilter(BaseModel):
    min_age: Optional[int]
    max_age: Optional[int]
    country: Optional[str]
    gender: Optional[str]

