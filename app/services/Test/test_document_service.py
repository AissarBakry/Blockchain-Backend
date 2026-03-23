import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException

from app.services.document_service import (
    sign_document,
    get_documents_with_persons
)


# ===============================
# sign_document
# ===============================

@patch("app.services.document_service.build_qr")
@patch("app.services.document_service.sha256_hex")
@patch("app.services.document_service.supabase")
def test_sign_document_success(mock_supabase, mock_hash, mock_qr):

    # Mock hash
    mock_hash.return_value = "fake_hash"

    # Mock QR
    mock_qr.return_value = "fake_qr_base64"

    # Mock Supabase response
    mock_execute = MagicMock()
    mock_execute.data = [{
        "id": 1,
        "doc_hash": "fake_hash"
    }]

    mock_supabase.from_.return_value.insert.return_value.execute.return_value = mock_execute

    result = sign_document(
        owner_user_id="user123",
        doc_name="test.pdf",
        file_bytes=b"contenido",
        mime_type="application/pdf"
    )

    assert result["doc_hash"] == "fake_hash"
    mock_hash.assert_called_once()
    mock_qr.assert_called_once()


@patch("app.services.document_service.build_qr")
@patch("app.services.document_service.sha256_hex")
@patch("app.services.document_service.supabase")
def test_sign_document_exception(mock_supabase, mock_hash, mock_qr):

    mock_hash.return_value = "fake_hash"
    mock_qr.return_value = "fake_qr"

    mock_execute = MagicMock()
    mock_execute.data = None  # Simula error DB

    mock_supabase.from_.return_value.insert.return_value.execute.return_value = mock_execute

    with pytest.raises(RuntimeError):
        sign_document(
            owner_user_id="user123",
            doc_name="test.pdf",
            file_bytes=b"contenido",
            mime_type="application/pdf"
        )


# ===============================
# get_documents_with_persons
# ===============================

@patch("app.services.document_service.supabase")
def test_get_documents_with_persons_success(mock_supabase):

    mock_execute = MagicMock()
    mock_execute.data = [{"id": 1, "doc_name": "archivo.pdf"}]

    mock_supabase.from_.return_value.select.return_value.execute.return_value = mock_execute

    result = get_documents_with_persons()

    assert len(result) == 1
    assert result[0]["doc_name"] == "archivo.pdf"


@patch("app.services.document_service.supabase")
def test_get_documents_with_persons_not_found(mock_supabase):

    mock_execute = MagicMock()
    mock_execute.data = None

    mock_supabase.from_.return_value.select.return_value.execute.return_value = mock_execute

    with pytest.raises(HTTPException) as exc:
        get_documents_with_persons()

    assert exc.value.status_code == 404
