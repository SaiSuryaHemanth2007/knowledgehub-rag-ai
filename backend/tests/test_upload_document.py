from io import BytesIO

import pytest
from fastapi import UploadFile

from app.application.services.file_storage import FileStorageService
from app.application.use_cases import upload_document as upload_module


def test_failed_ingestion_removes_file_and_document_record(
    monkeypatch,
    tmp_path,
):
    class FakeRepository:
        deleted_ids = []

        def create(self, document):
            document.id = 42
            return document

        def delete(self, document_id):
            self.deleted_ids.append(document_id)

    class FakeProcessor:
        def extract_text(self, file_path):
            return "document text"

    class FakeProcessingPipeline:
        def process(self, document_id, extracted_text):
            return []

    class FailingEmbeddingPipeline:
        def __init__(self, db):
            pass

        def process(self, chunks):
            raise RuntimeError("Embedding provider unavailable")

    class FakeDatabase:
        def rollback(self):
            pass

    repository = FakeRepository()
    monkeypatch.setattr(
        upload_module,
        "DocumentProcessor",
        FakeProcessor,
    )
    monkeypatch.setattr(
        upload_module,
        "DocumentProcessingPipeline",
        FakeProcessingPipeline,
    )
    monkeypatch.setattr(
        upload_module,
        "EmbeddingStoragePipeline",
        FailingEmbeddingPipeline,
    )

    storage = FileStorageService(
        upload_dir=str(tmp_path),
        max_file_size_bytes=100,
    )
    use_case = upload_module.UploadDocumentUseCase(
        repository=repository,
        storage=storage,
        db=FakeDatabase(),
    )

    with pytest.raises(RuntimeError, match="Embedding provider unavailable"):
        use_case.execute(
            title="Test document",
            file=UploadFile(
                filename="notes.txt",
                file=BytesIO(b"document"),
            ),
        )

    assert repository.deleted_ids == [42]
    assert list(tmp_path.iterdir()) == []
