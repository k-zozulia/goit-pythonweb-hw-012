from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


def test_register_user(client: TestClient, db):
    """Test user registration"""
    with patch("app.services.email.send_verification_email") as mock_email:
        mock_email.return_value = True

        response = client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "password123",
                "role": "user",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert data["is_verified"] is False


def test_register_user_duplicate_email(client: TestClient, user):
    """Test registration with duplicate email"""
    response = client.post(
        "/auth/register",
        json={
            "email": user.email,
            "username": "different",
            "password": "password123",
            "role": "user",
        },
    )

    assert response.status_code == 409
    assert "email already exists" in response.json()["detail"]


def test_login_user(client: TestClient, user):
    """Test user login"""
    response = client.post(
        "/auth/login", json={"email": user.email, "password": "testpassword123"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials(client: TestClient, user):
    """Test login with invalid credentials"""
    response = client.post(
        "/auth/login", json={"email": user.email, "password": "wrongpassword"}
    )

    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]


def test_login_unverified_user(client: TestClient, db):
    """Test login with unverified user"""
    from app.models import User
    from app.auth_service import get_password_hash

    unverified_user = User(
        email="unverified@example.com",
        username="unverified",
        hashed_password=get_password_hash("password123"),
        is_verified=False,
        role="user",
    )
    db.add(unverified_user)
    db.commit()

    response = client.post(
        "/auth/login",
        json={"email": "unverified@example.com", "password": "password123"},
    )

    assert response.status_code == 401


def test_get_current_user_info(client: TestClient, user_token):
    """Test getting current user info"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert "email" in data
    assert "username" in data


def test_get_current_user_info_invalid_token(client: TestClient):
    """Test getting current user info with invalid token"""
    headers = {"Authorization": "Bearer invalidtoken"}
    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 403


def test_update_current_user(client: TestClient, user_token):
    """Test updating current user"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.put("/auth/me", json={"username": "updateduser"}, headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "updateduser"


def test_upload_avatar_admin_only(client: TestClient, user_token):
    """Test avatar upload - only admin allowed"""
    headers = {"Authorization": f"Bearer {user_token}"}

    # Mock file upload
    files = {"file": ("test.jpg", b"fake image data", "image/jpeg")}
    response = client.post("/auth/upload-avatar", files=files, headers=headers)

    assert response.status_code == 403
    assert "Only admins can change avatar" in response.json()["detail"]


def test_upload_avatar_admin(client: TestClient, admin_token):
    """Test avatar upload as admin"""
    headers = {"Authorization": f"Bearer {admin_token}"}

    with patch("cloudinary.uploader.upload") as mock_upload:
        mock_upload.return_value = {"secure_url": "https://example.com/avatar.jpg"}

        files = {"file": ("test.jpg", b"fake image data", "image/jpeg")}
        response = client.post("/auth/upload-avatar", files=files, headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert "avatar_url" in data


def test_upload_avatar_cloudinary_error(client: TestClient, admin_token):
    """Test avatar upload with Cloudinary error"""
    headers = {"Authorization": f"Bearer {admin_token}"}

    with patch("cloudinary.uploader.upload", side_effect=Exception("Upload failed")):
        files = {"file": ("test.jpg", b"fake image data", "image/jpeg")}
        response = client.post("/auth/upload-avatar", files=files, headers=headers)

        assert response.status_code == 400
        assert "Error uploading avatar" in response.json()["detail"]


def test_verify_email_invalid_token(client: TestClient):
    """Test email verification with invalid token"""
    response = client.get("/auth/verify-email/invalidtoken")

    assert response.status_code == 422


def test_verify_email_user_not_found(client: TestClient):
    """Test email verification for non-existent user"""
    from app.auth_service import create_email_token

    token = create_email_token({"sub": "nonexistent@example.com"})
    response = client.get(f"/auth/verify-email/{token}")

    assert response.status_code == 404


def test_request_verify_email(client: TestClient, user):
    """Test requesting verification email"""
    with patch("app.services.email.send_verification_email") as mock_email:
        mock_email.return_value = True

        response = client.post("/auth/request-verify-email", json={"email": user.email})

        assert response.status_code == 200
        assert "already verified" in response.json()["message"]


def test_request_verify_email_nonexistent(client: TestClient):
    """Test requesting verification email for non-existent user"""
    with patch("app.services.email.send_verification_email") as mock_email:
        mock_email.return_value = True

        response = client.post(
            "/auth/request-verify-email", json={"email": "nonexistent@example.com"}
        )

        assert response.status_code == 200
        assert "verification link has been sent" in response.json()["message"]


def test_request_password_reset(client: TestClient, user):
    """Test requesting password reset"""
    with patch("app.services.email.send_password_reset_email") as mock_email:
        mock_email.return_value = True

        response = client.post(
            "/auth/request-password-reset", json={"email": user.email}
        )

        assert response.status_code == 200
        assert "Password reset email sent" in response.json()["message"]


def test_request_password_reset_nonexistent(client: TestClient):
    """Test requesting password reset for non-existent user"""
    with patch("app.services.email.send_password_reset_email") as mock_email:
        mock_email.return_value = True

        response = client.post(
            "/auth/request-password-reset", json={"email": "nonexistent@example.com"}
        )

        assert response.status_code == 200
        assert "password reset link has been sent" in response.json()["message"]


def test_reset_password(client: TestClient, user):
    """Test password reset"""
    from app.auth_service import create_password_reset_token

    token = create_password_reset_token({"sub": user.email})

    response = client.post(
        "/auth/reset-password", json={"token": token, "new_password": "newpassword123"}
    )

    assert response.status_code == 200
    assert "Password reset successfully" in response.json()["message"]


def test_reset_password_invalid_token(client: TestClient):
    """Test password reset with invalid token"""
    response = client.post(
        "/auth/reset-password",
        json={"token": "invalidtoken", "new_password": "newpassword123"},
    )

    assert response.status_code == 422


def test_reset_password_user_not_found(client: TestClient):
    """Test password reset for non-existent user"""
    from app.auth_service import create_password_reset_token

    token = create_password_reset_token({"sub": "nonexistent@example.com"})

    response = client.post(
        "/auth/reset-password", json={"token": token, "new_password": "newpassword123"}
    )

    assert response.status_code == 404
