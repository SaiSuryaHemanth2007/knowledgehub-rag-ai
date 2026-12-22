# KnowledgeHub RAG AI

KnowledgeHub is a document question-answering application. The backend accepts PDF, DOCX, and TXT files, extracts and chunks their text, stores embeddings and document chunks in PostgreSQL with pgvector, and uses retrieval context to generate cited responses. The frontend is a Next.js chat and document-upload UI.

## Requirements

- Docker Compose for PostgreSQL with pgvector, or a PostgreSQL 16 database with the pgvector extension.
- Python 3.12 for the backend and Node.js for the frontend.
- Google AI and Groq API keys for document embedding and answer generation.

## Run locally

1. Start the database from the repository root:

   ```sh
   docker compose up -d postgres
   ```

2. Configure the backend:

   ```sh
   cd backend
   cp .env.example .env
   ```

   Set `GOOGLE_API_KEY` and `GROQ_API_KEY` in `backend/.env`. For a backend running on the host, set `DATABASE_URL` to use `localhost:5432` (the example file uses the Docker service hostname `postgres`). `MAX_UPLOAD_SIZE_BYTES` defaults to 26,214,400 bytes (25 MiB).

3. Install and start the API from the `backend` directory:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements/dev.txt
   uvicorn app.main:app --reload
   ```

   On Windows, activate with `.venv\Scripts\Activate.ps1`. The API listens on `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`.

4. Start the frontend in a second terminal:

   ```sh
   cd frontend
   npm ci
   ```

   Set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local`, then run:

   ```sh
   npm run dev
   ```

   The frontend is available at `http://localhost:3000`.

To run the backend and database in containers instead, create `backend/.env` with valid provider keys and run `docker compose up --build` from the repository root.

## RAG flow and endpoints

Uploaded files are stored under `backend/uploads/`, parsed, and split into chunks. The embedding pipeline stores vectors in PostgreSQL/pgvector; chat requests retrieve relevant chunks and pass their context to the language model. Responses include source metadata for the retrieved documents.

- `POST /documents/upload` — upload a document using multipart form fields `title` and `file`.
- `GET /documents` and `GET /documents/{document_id}` — list or retrieve document metadata.
- `POST /chat` — generate a complete answer.
- `POST /chat/stream` — stream answer tokens over server-sent events.
- `GET /health` — basic health response.

Only PDF, DOCX, and TXT uploads are accepted. Uploads are limited to 25 MiB by default; configure `MAX_UPLOAD_SIZE_BYTES` to change the limit.

## Tests

From the `backend` directory, install the development dependencies and run:

```sh
python -m pip install -r requirements/dev.txt
python -m pytest
```

The automated suite is under `backend/tests/` and uses mocks for provider/database-facing behavior. Older `backend/test_*.py` files are manual scripts and are intentionally excluded from pytest discovery.

## Security and production readiness

Authentication and tenant isolation are not implemented. Document, conversation, and chat endpoints do not establish a user identity, and retrieval is not scoped to an owner or knowledge base. Do not expose this service publicly or use it for multi-user private data until identity, resource ownership, authorization, and retrieval filtering are designed and implemented together.
