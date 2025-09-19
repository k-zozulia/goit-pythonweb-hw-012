from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
import cloudinary
import cloudinary.uploader
from decouple import config

from app import schemas
from app.database import get_db
from app.auth_service import (
    authenticate_user, create_access_token, get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES, get_email_from_token
)
from app.crud import users as user_crud
from app.services import email as email_service

limiter = Limiter(key_func=get_remote_address)

cloudinary.config(
    cloud_name=config("CLOUDINARY_NAME"),
    api_key=config("CLOUDINARY_API_KEY"),
    api_secret=config("CLOUDINARY_API_SECRET")
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
        user: schemas.UserCreate,
        background_tasks: BackgroundTasks,
        request: Request,
        db: Session = Depends(get_db)
):
    db_user = user_crud.create_user(db=db, user=user)

    background_tasks.add_task(
        email_service.send_verification_email,
        db_user.email,
        db_user.username,
        str(request.base_url)
    )

    return db_user


@router.post("/login", response_model=schemas.Token)
def login_user(
        user_login: schemas.UserLogin,
        db: Session = Depends(get_db)
):

    user = authenticate_user(db, user_login.email, user_login.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password, or email not verified",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=schemas.UserResponse)
@limiter.limit("10/minute")
def get_current_user_info(
        request: Request,
        current_user: schemas.UserResponse = Depends(get_current_user)
):
    return current_user


@router.put("/me", response_model=schemas.UserResponse)
def update_current_user(
        user_update: schemas.UserUpdate,
        current_user: schemas.UserResponse = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    updated_user = user_crud.update_user(db, current_user.id, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return updated_user


@router.post("/upload-avatar")
def upload_avatar(
        file: UploadFile = File(...),
        current_user: schemas.UserResponse = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    try:
        result = cloudinary.uploader.upload(
            file.file,
            folder=f"avatars/{current_user.id}",
            public_id=f"avatar_{current_user.id}",
            overwrite=True,
            resource_type="image"
        )

        avatar_url = result.get("secure_url")
        user_update = schemas.UserUpdate(avatar=avatar_url)
        updated_user = user_crud.update_user(db, current_user.id, user_update)

        return {
            "message": "Avatar uploaded successfully",
            "avatar_url": avatar_url
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error uploading avatar: {str(e)}"
        )


@router.get("/verify-email/{token}")
def verify_email(token: str, db: Session = Depends(get_db)):
    try:
        email = get_email_from_token(token)

        user = user_crud.verify_user_email(db, email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already verified"
            )

        return {"message": "Email verified successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Verification failed: {str(e)}"
        )

@router.post("/request-verify-email")
@limiter.limit("3/hour")
def request_verify_email(
        request_data: schemas.RequestEmail,
        background_tasks: BackgroundTasks,
        request: Request,
        db: Session = Depends(get_db)
):
    user = user_crud.get_user_by_email(db, request_data.email)

    if not user:
        return {"message": "If the email exists, a verification link has been sent"}

    if user.is_verified:
        return {"message": "Email already verified"}

    background_tasks.add_task(
        email_service.send_verification_email,
        user.email,
        user.username,
        str(request.base_url)
    )

    return {"message": "Verification email sent. Please check your inbox."}

