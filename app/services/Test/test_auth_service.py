import pytest
from unittest.mock import patch
from fastapi import HTTPException

from app.services.auth_service import (
    forgot_password_service,
    update_password_service
)

@patch("app.services.auth_service.get_supabase")
def test_forgot_password_success(mock_supabase):

    mock_supabase.auth.reset_password_for_email.return_value = {}

    response = forgot_password_service("test@gmail.com")

    mock_supabase.auth.reset_password_for_email.assert_called_once_with(
        "test@gmail.com"
    )

    assert "correo" in response["message"]

@patch("app.services.auth_service.get_supabase")
def test_forgot_password_exception(mock_supabase):

    mock_supabase.auth.reset_password_for_email.side_effect = Exception()

    response = forgot_password_service("test@gmail.com")

    assert "correo" in response["message"]

@patch("app.services.auth_service.get_supabase")
def test_update_password_success(mock_supabase):

    mock_supabase.auth.update_user.return_value = {}

    response = update_password_service("token", "new_pass")

    mock_supabase.auth.update_user.assert_called_once_with(
        {"password": "new_pass"},
        access_token="token"
    )

    assert "actualizada" in response["message"]

@patch("app.services.auth_service.get_supabase")
def test_update_password_exception(mock_supabase):

    mock_supabase.auth.update_user.side_effect = Exception("fail")

    with pytest.raises(HTTPException) as exc:
        update_password_service("token", "new_pass")

    assert exc.value.status_code == 400
