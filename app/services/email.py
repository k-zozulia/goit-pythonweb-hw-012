from pathlib import Path
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from fastapi_mail.errors import ConnectionErrors
from pydantic import EmailStr
from decouple import config
from app.auth_service import create_email_token


conf = ConnectionConfig(
    MAIL_USERNAME=config("MAIL_USERNAME"),
    MAIL_PASSWORD=config("MAIL_PASSWORD"),
    MAIL_FROM=config("MAIL_FROM"),
    MAIL_PORT=int(config("MAIL_PORT", default=465)),
    MAIL_SERVER=config("MAIL_SERVER"),
    MAIL_FROM_NAME=config("MAIL_FROM_NAME", default="Contacts API"),
    MAIL_STARTTLS=config("MAIL_STARTTLS", default=False, cast=bool),
    MAIL_SSL_TLS=config("MAIL_SSL_TLS", default=True, cast=bool),
    USE_CREDENTIALS=config("USE_CREDENTIALS", default=True, cast=bool),
    VALIDATE_CERTS=config("VALIDATE_CERTS", default=True, cast=bool),
    TEMPLATE_FOLDER=Path(__file__).parent / "templates",
)


async def send_verification_email(email: EmailStr, username: str, host: str):
    try:
        token = create_email_token({"sub": str(email)})

        message = MessageSchema(
            subject="Confirm your email address",
            recipients=[email],
            template_body={
                "host": host,
                "username": username,
                "token": token,
            },
            subtype=MessageType.html,
        )

        fm = FastMail(conf)
        await fm.send_message(message, template_name="verify_email.html")
        return True

    except ConnectionErrors as err:
        print(f"Email sending error: {err}")
        return False
