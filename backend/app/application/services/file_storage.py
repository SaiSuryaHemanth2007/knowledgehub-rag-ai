import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings


class InvalidUploadError(ValueError):
    """Raised when an uploaded file is empty or unsupported."""


class UnsupportedFileTypeError(InvalidUploadError):
    """Raised when an uploaded file has an unsupported extension."""


class EmptyUploadError(InvalidUploadError):
    """Raised when an uploaded file has no content."""


class UploadTooLargeError(ValueError):
    """Raised when an uploaded file exceeds the configured size limit."""


class FileStorageService:
    """
    Handles storing and deleting uploaded files.
    """

    CHUNK_SIZE = 1024 * 1024
    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

    def __init__(
        self,
        upload_dir: str = "uploads",
        max_file_size_bytes: int | None = None,
    ):
        self.upload_dir = Path(upload_dir)
        self.max_file_size_bytes = (
            max_file_size_bytes
            if max_file_size_bytes is not None
            else settings.MAX_UPLOAD_SIZE_BYTES
        )
        if self.max_file_size_bytes <= 0:
            raise ValueError("Maximum upload size must be greater than zero.")

        self.upload_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    # =====================================================
    # Save File
    # =====================================================

    def save(
        self,
        file: UploadFile,
    ) -> dict:
        """
        Save an uploaded file.

        Returns:
            Dictionary containing file metadata.
        """

        original_filename = Path(
            (file.filename or "").replace("\\", "/")
        ).name
        if not original_filename:
            raise UnsupportedFileTypeError(
                "A filename with a supported extension is required."
            )
        if len(original_filename) > 255:
            raise InvalidUploadError(
                "Filename must be 255 characters or fewer."
            )
        extension = Path(original_filename).suffix.lower()

        if extension not in self.SUPPORTED_EXTENSIONS:
            raise UnsupportedFileTypeError(
                "Only PDF, DOCX, and TXT files are supported."
            )

        stored_filename = (
            f"{uuid4()}{extension}"
        )

        destination = (
            self.upload_dir /
            stored_filename
        )

        file_size = 0
        try:
            with destination.open("wb") as output:
                while True:
                    content = file.file.read(self.CHUNK_SIZE)
                    if not content:
                        break

                    file_size += len(content)
                    if file_size > self.max_file_size_bytes:
                        raise UploadTooLargeError(
                            "Uploaded file exceeds the configured size limit."
                        )

                    output.write(content)

            if file_size == 0:
                raise EmptyUploadError(
                    "Uploaded file must not be empty."
                )
        except Exception:
            if destination.exists():
                destination.unlink()
            raise

        return {
            "path": str(destination),
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_type": (
                file.content_type
                or mimetypes.guess_type(original_filename)[0]
                or "application/octet-stream"
            ),
            "file_size": file_size,
        }

    # =====================================================
    # Delete File
    # =====================================================

    def delete(
        self,
        stored_filename: str,
    ) -> bool:
        """
        Delete an uploaded file.

        Returns:
            True if the file was deleted.
            False if the file does not exist.
        """

        file_path = (
            self.upload_dir /
            stored_filename
        )

        if not file_path.exists():
            return False

        file_path.unlink()

        return True
