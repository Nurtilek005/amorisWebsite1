from sqlalchemy import Column, Integer, String, TIMESTAMP, DateTime, ForeignKey, Date, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from database import Base
from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True, nullable=True)  # имя пользователя
    email = Column(String, unique=True, index=True)  # email
    first_name = Column(String)
    surname = Column(String)
    password = Column(String, nullable=True)
    registered_at = Column(TIMESTAMP, default=datetime.utcnow)
    photo_file_id = Column(String, nullable=True)
    is_online = Column(Boolean, default=False)
    login_provider = Column(String, default="local")
    last_username_change = Column(DateTime, default=datetime.utcnow)  # дата последней смены ника

class EmailConfirmation(Base):
    __tablename__ = "email_confirmations"

    email = Column(String, primary_key=True, index=True)
    code = Column(String)
    expires_at = Column(DateTime)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    attempts = Column(Integer, default=0)                # ← попытки
    last_sent_at = Column(DateTime, nullable=True)       # ← для таймера 30 секунд


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), unique=True, index=True)

    # Основная информация
    user_gender = Column(String, nullable=True)         # пол: "male", "female" и т.д.
    user_age = Column(Integer, nullable=True)           # возраст (число)
    user_height = Column(Integer, nullable=True)        # рост (в см)
    user_city = Column(String, nullable=True)           # город
    user_country = Column(String, nullable=True)        # страна

    # Информация для анкеты
    user_hobby = Column(String, nullable=True)          # хобби
    user_purpose = Column(String, nullable=True)        # цель знакомства (например: "дружба", "отношения", "общение")
    user_about_me = Column(String, nullable=True)       # описание себя
    user_looking_for = Column(String, nullable=True)    # кого ищет
    user_avatar = Column(String, nullable=True)         # путь к аватару (URL или file_id)
    user_name = Column(String, nullable=True)  # Имя, указанное в анкете

    # Связь с пользователем
    user = relationship("User", backref="profile")


class UserPartner(Base):
    __tablename__ = "user_partners"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"))
    partner_id = Column(String, ForeignKey("users.user_id"))

    together_since = Column(Date, nullable=True)
    important_date_desc = Column(Text, nullable=True)
    have_children = Column(Boolean, default=False)
    love_language = Column(Text, nullable=True)
    important_reminders = Column(Text, nullable=True)
    traditions = Column(Text, nullable=True)
    important_places = Column(Text, nullable=True)
    shared_dream = Column(Text, nullable=True)
    goals_year = Column(Text, nullable=True)
    custom_reminders = Column(Text, nullable=True)
    wants_recommendations = Column(Boolean, default=False)
    status = Column(String, default="pending")  # pending / accepted / rejected

    __table_args__ = (UniqueConstraint("user_id", "partner_id", name="uq_user_partner"),)

class Task(Base):
        __tablename__ = "tasks"

        id = Column(Integer, primary_key=True, index=True)
        sender_id = Column(String, ForeignKey("users.user_id"), nullable=False)
        receiver_id = Column(String, ForeignKey("users.user_id"), nullable=True)  # если персонально
        pair_id = Column(Integer, ForeignKey("user_partners.id"), nullable=True)  # если общее
        type = Column(String, nullable=False)  # 'personal' или 'shared'
        content = Column(Text, nullable=False)
        status = Column(String, default="pending")  # 'pending', 'done'
        done_by_sender = Column(Boolean, default=False)
        done_by_receiver = Column(Boolean, default=False)
        created_at = Column(DateTime, default=datetime.utcnow)
class FriendRequest(Base):
    __tablename__ = "friend_requests"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(String, ForeignKey("users.user_id"))
    receiver_id = Column(String, ForeignKey("users.user_id"))
    status = Column(String, default="pending")  # pending / accepted / rejected
    created_at = Column(DateTime, default=datetime.utcnow)

class Friendship(Base):
    __tablename__ = "friendships"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"))
    friend_id = Column(String, ForeignKey("users.user_id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("user_id", "friend_id", name="uq_user_friend"),)

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(String, ForeignKey("users.user_id"))
    receiver_id = Column(String, ForeignKey("users.user_id"))
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class City(Base):
    __tablename__ = "city"

    id = Column(Integer, primary_key=True, index=True)
    country = Column(String)
    city = Column(String)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)  # кому
    sender_id = Column(String)            # от кого
    type = Column(String)                 # например: "friend_request"
    message = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_read = Column(Boolean, default=False)
