import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException

from app.services.person_service import (
    create_user_and_person,
    get_persons
)
from app.schemas.person_schema import PersonCreate


# ----------------------------
# CREATE USER AND PERSON
# ----------------------------

@patch("app.services.person_service.supabase")
def test_create_user_and_person_success(mock_supabase):

    # Mock Auth user response
    mock_user = MagicMock()
    mock_user.id = "123"

    mock_auth_response = MagicMock()
    mock_auth_response.user = mock_user

    mock_supabase.auth.sign_up.return_value = mock_auth_response

    # Mock insert response
    mock_insert_response = MagicMock()
    mock_supabase.table.return_value.insert.return_value.execute.return_value = mock_insert_response

    person = PersonCreate(
        email="test@gmail.com",
        password="123456",
        name="Juan",
        last_name="Perez",
        second_last_name="Lopez",
        phone="78747903",
        user_type="ADMIN"
    )

    result = create_user_and_person(person)

    mock_supabase.auth.sign_up.assert_called_once()
    mock_supabase.table.assert_called_once_with("person")

    assert result == mock_insert_response


# ----------------------------
# AUTH USER CREATION FAIL
# ----------------------------

@patch("app.services.person_service.supabase")
def test_create_user_and_person_auth_fail(mock_supabase):

    mock_auth_response = MagicMock()
    mock_auth_response.user = None

    mock_supabase.auth.sign_up.return_value = mock_auth_response

    person = PersonCreate(
        email="fail@test.com",
        password="123",
        name="Test",
        last_name="Fail",
        second_last_name="Fail",
        phone="000",
        user_type="CLIENT"
    )

    with pytest.raises(HTTPException) as exc:
        create_user_and_person(person)

    assert exc.value.status_code == 400


# ----------------------------
# GET PERSONS SUCCESS
# ----------------------------

@patch("app.services.person_service.supabase")
def test_get_persons_success(mock_supabase):

    mock_response = MagicMock()
    mock_response.data = [{"id": 1, "name": "Juan"}]

    mock_supabase.from_.return_value.select.return_value.execute.return_value = mock_response

    result = get_persons()

    assert result == mock_response.data


# ----------------------------
# GET PERSONS EMPTY
# ----------------------------

@patch("app.services.person_service.supabase")
def test_get_persons_empty(mock_supabase):

    mock_response = MagicMock()
    mock_response.data = []

    mock_supabase.from_.return_value.select.return_value.execute.return_value = mock_response

    with pytest.raises(HTTPException) as exc:
        get_persons()

    assert exc.value.status_code == 404
