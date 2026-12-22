from types import SimpleNamespace

import pytest

from app.application.services.embeddings import embedding_service


class FakeClientError(Exception):
    pass


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def embed_content(self, **kwargs):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def make_service(monkeypatch, outcomes):
    monkeypatch.setattr(
        embedding_service,
        "ClientError",
        FakeClientError,
    )
    service = embedding_service.EmbeddingService.__new__(
        embedding_service.EmbeddingService
    )
    service.client = SimpleNamespace(
        models=FakeModels(outcomes)
    )
    return service


def test_rate_limit_retry_succeeds_after_backoff(monkeypatch):
    expected = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1, 0.2])]
    )
    service = make_service(
        monkeypatch,
        [FakeClientError("429 RESOURCE_EXHAUSTED"), expected],
    )
    delays = []
    monkeypatch.setattr(embedding_service.time, "sleep", delays.append)

    result = service.generate_embeddings(["text"])

    assert result == [[0.1, 0.2]]
    assert service.client.models.calls == 2
    assert delays == [1]


def test_rate_limit_retries_are_bounded(monkeypatch):
    service = make_service(
        monkeypatch,
        [FakeClientError("429")] * 3,
    )
    delays = []
    monkeypatch.setattr(embedding_service.time, "sleep", delays.append)

    with pytest.raises(FakeClientError, match="429"):
        service.generate_embeddings(["text"])

    assert service.client.models.calls == 3
    assert delays == [1, 2]


def test_non_rate_limit_provider_error_is_not_retried(monkeypatch):
    service = make_service(
        monkeypatch,
        [FakeClientError("invalid API key")],
    )
    delays = []
    monkeypatch.setattr(embedding_service.time, "sleep", delays.append)

    with pytest.raises(FakeClientError, match="invalid API key"):
        service.generate_embeddings(["text"])

    assert service.client.models.calls == 1
    assert delays == []
