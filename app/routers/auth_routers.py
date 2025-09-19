from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
import cloudinary
import cloudinary.uploader
from decouple import config
from fastapi import Request


from app import schemas
from app.database import get_db
from app.auth_service import authenticate_user, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from app.crud import users as user_crud

limiter = Limiter(key_func=get_remote_address)

cloudinary.config(
    cloud_name=config("CLOUDINARY_NAME"),
    api_key=config("CLOUDINARY_API_KEY"),
    api_secret=config("CLOUDINARY_API_SECRET")
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    return user_crud.create_user(db=db, user=user)


@router.post("/login", response_model=schemas.Token)
def login_user(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db)
):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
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


@router.post("/verify-email/{user_id}")
def verify_email(user_id: int, db: Session = Depends(get_db)):
    user = user_crud.verify_user_email(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return {"message": "Email verified successfully"}