import pytest
from unittest.mock import patch, AsyncMock
from fastapi_mail.errors import ConnectionErrors
from app.services.email import send_verification_email, send_password_reset_email
from app.auth_service import create_email_token, create_password_reset_token


@pytest.mark.asyncio
async def test_send_verification_email_success():
    """Test successful sending of verification email"""
    with patch("app.services.email.FastMail") as mock_fastmail:
        mock_fm_instance = AsyncMock()
        mock_fastmail.return_value = mock_fm_instance
        mock_fm_instance.send_message.return_value = None

        email = "test@example.com"
        username = "testuser"
        host = "http://localhost"

        result = await send_verification_email(email, username, host)

        assert result is True
        mock_fastmail.assert_called_once()
        mock_fm_instance.send_message.assert_called_once()

        call_args = mock_fm_instance.send_message.call_args
        message = call_args[0][0]
        assert message.subject == "Confirm your email address"
        assert message.recipients == [email]
        assert message.template_body["username"] == username
        assert message.template_body["host"] == host
        assert message.template_body["token"] == create_email_token({"sub": str(email)})


@pytest.mark.asyncio
async def test_send_verification_email_failure():
    """Test verification email sending with connection error"""
    with patch("app.services.email.FastMail") as mock_fastmail:
        mock_fm_instance = AsyncMock()
        mock_fastmail.return_value = mock_fm_instance
        mock_fm_instance.send_message.side_effect = ConnectionErrors("SMTP error")

        email = "test@example.com"
        username = "testuser"
        host = "http://localhost"

        result = await send_verification_email(email, username, host)

        assert result is False
        mock_fastmail.assert_called_once()
        mock_fm_instance.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_password_reset_email_success():
    """Test successful sending of password reset email"""
    with patch("app.services.email.FastMail") as mock_fastmail:
        mock_fm_instance = AsyncMock()
        mock_fastmail.return_value = mock_fm_instance
        mock_fm_instance.send_message.return_value = None

        email = "test@example.com"
        username = "testuser"
        host = "http://localhost"

        result = await send_password_reset_email(email, username, host)

        assert result is True
        mock_fastmail.assert_called_once()
        mock_fm_instance.send_message.assert_called_once()

        call_args = mock_fm_instance.send_message.call_args
        message = call_args[0][0]
        assert message.subject == "Password Reset Request"
        assert message.recipients == [email]
        assert message.template_body["username"] == username
        assert message.template_body["host"] == host
        assert message.template_body["token"] == create_password_reset_token(
            {"sub": str(email)}
        )


@pytest.mark.asyncio
async def test_send_password_reset_email_failure():
    """Test password reset email sending with connection error"""
    with patch("app.services.email.FastMail") as mock_fastmail:
        mock_fm_instance = AsyncMock()
        mock_fastmail.return_value = mock_fm_instance
        mock_fm_instance.send_message.side_effect = ConnectionErrors("SMTP error")

        email = "test@example.com"
        username = "testuser"
        host = "http://localhost"

        result = await send_password_reset_email(email, username, host)

        assert result is False
        mock_fastmail.assert_called_once()
        mock_fm_instance.send_message.assert_called_once()
