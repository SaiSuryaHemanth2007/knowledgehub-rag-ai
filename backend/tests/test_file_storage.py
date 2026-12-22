from io import BytesIO

import pytest
from fastapi import UploadFile

from app.application.services.file_storage import (
    EmptyUploadError,
    FileStorageService,
    InvalidUploadError,
    UploadTooLargeError,
    UnsupportedFileTypeError,
)


def make_upload(filename: str, content: bytes) -> UploadFile:
    return UploadFile(
        filename=filename,
        file=BytesIO(content),
    )


def test_save_streams_supported_file_and_sanitizes_filename(tmp_path):
    storage = FileStorageService(
        upload_dir=str(tmp_path),
        max_file_size_bytes=10,
    )

    saved = storage.save(
        make_upload(r"..\notes.txt", b"hello")
    )

    assert saved["original_filename"] == "notes.txt"
    assert saved["file_size"] == 5
    assert saved["file_type"] == "text/plain"
    assert (tmp_path / saved["stored_filename"]).read_bytes() == b"hello"


def test_save_rejects_file_over_limit_and_removes_partial_file(tmp_path):
    storage = FileStorageService(
        upload_dir=str(tmp_path),
        max_file_size_bytes=3,
    )

    with pytest.raises(UploadTooLargeError):
        storage.save(make_upload("notes.txt", b"four"))

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("filename", "content", "error"),
    [
        ("notes.exe", b"content", UnsupportedFileTypeError),
        ("empty.txt", b"", EmptyUploadError),
        ("", b"content", UnsupportedFileTypeError),
        ("a" * 256 + ".txt", b"content", InvalidUploadError),
    ],
)
def test_save_rejects_invalid_files(tmp_path, filename, content, error):
    storage = FileStorageService(
        upload_dir=str(tmp_path),
        max_file_size_bytes=10,
    )

    with pytest.raises(error):
        storage.save(make_upload(filename, content))

    assert list(tmp_path.iterdir()) == []
