import importlib
from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile

from app.application.services.file_storage import (
    EmptyUploadError,
    InvalidUploadError,
    UploadTooLargeError,
    UnsupportedFileTypeError,
)


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (UploadTooLargeError("too large"), 413),
        (UnsupportedFileTypeError("unsupported"), 415),
        (InvalidUploadError("invalid"), 400),
        (EmptyUploadError("empty"), 400),
    ],
)
def test_upload_endpoint_returns_client_error_for_invalid_upload(
    monkeypatch,
    error,
    status_code,
):
    documents_module = importlib.import_module(
        "app.api.routers.documents"
    )

    class FakeRepository:
        def __init__(self, db):
            pass

    class FakeStorage:
        pass

    class FailingUploadUseCase:
        def __init__(self, repository, storage, db):
            pass

        def execute(self, title, file):
            raise error

    monkeypatch.setattr(
        documents_module,
        "DocumentRepository",
        FakeRepository,
    )
    monkeypatch.setattr(
        documents_module,
        "FileStorageService",
        FakeStorage,
    )
    monkeypatch.setattr(
        documents_module,
        "UploadDocumentUseCase",
        FailingUploadUseCase,
    )

    with pytest.raises(HTTPException) as raised:
        documents_module.upload_document(
            title="Test document",
            file=UploadFile(
                filename="test.txt",
                file=BytesIO(b"content"),
            ),
            db=object(),
        )

    assert raised.value.status_code == status_code
