import importlib
from types import SimpleNamespace

from app.api.schemas.chat import ChatRequest


def test_non_streaming_chat_passes_history_to_rag(monkeypatch):
    chat_module = importlib.import_module("app.api.routers.chat")
    history = [{"role": "user", "content": "Earlier question"}]
    captured = {}

    class FakeConversationService:
        def __init__(self, db):
            pass

        def create(self, title):
            return SimpleNamespace(id=12, title=title)

    class FakeMessageService:
        def __init__(self, db):
            pass

        def get_history(self, conversation_id):
            return history

        def create(self, **kwargs):
            pass

    class FakeRAGService:
        def __init__(self, db):
            pass

        def ask(self, **kwargs):
            captured.update(kwargs)
            return {"answer": "Answer", "sources": []}

    monkeypatch.setattr(
        chat_module,
        "ConversationService",
        FakeConversationService,
    )
    monkeypatch.setattr(chat_module, "MessageService", FakeMessageService)
    monkeypatch.setattr(chat_module, "RAGService", FakeRAGService)

    response = chat_module.chat(
        ChatRequest(question="Follow-up question"),
        db=object(),
    )

    assert captured == {
        "question": "Follow-up question",
        "history": history,
    }
    assert response.answer == "Answer"
    assert response.conversation_id == 12
