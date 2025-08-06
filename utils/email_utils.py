import smtplib, ssl
from email.message import EmailMessage
from dotenv import load_dotenv
import os


load_dotenv()
EMAIL_ADDRESS = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

# 📧 Отправка кода подтверждения на email при регистрации
def send_confirmation_code(to_email: str, code: str):
    msg = EmailMessage()
    msg["Subject"] = "Подтверждение почты"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg.set_content(f"Ваш код подтверждения: {code}")

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            print("📡 Подключаемся к SMTP-серверу...")
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            print("✅ Успешный логин в SMTP")
            server.send_message(msg)
            print("📨 Сообщение отправлено")
    except smtplib.SMTPAuthenticationError as e:
        print(f"❌ SMTP ошибка авторизации: {e.smtp_code} — {e.smtp_error}")
        raise
    except Exception as e:
        print(f"❌ Общая ошибка при отправке письма: {e}")
        raise


# 💌 Отправка письма с приглашением в партнёрство
def send_partner_invite_email(to_email: str, sender_name: str):
    msg = EmailMessage()
    msg["Subject"] = f"{sender_name} хочет стать вашим партнёром"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg.set_content(f"{sender_name} отправил вам запрос на партнёрство. Перейдите на сайт, чтобы подтвердить.")

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)


# 📝 Отправка email с текстом задания от партнёра
def send_task_email(to_email: str, sender_name: str, task_text: str):
            msg = EmailMessage()
            msg["Subject"] = f"{sender_name} отправил вам задание"
            msg["From"] = EMAIL_ADDRESS
            msg["To"] = to_email
            msg.set_content(
                f"{sender_name} отправил вам задание:\n\n"
                f"{task_text}\n\n"
                f"Перейдите на сайт, чтобы посмотреть и выполнить его."
            )

            context = ssl.create_default_context()
            try:
                with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
                    server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
                    server.send_message(msg)
            except Exception as e:
                print(f"❌ Ошибка при отправке задания: {e}")


