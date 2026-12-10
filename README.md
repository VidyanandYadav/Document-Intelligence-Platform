# 🧠 EKIS — Enterprise Knowledge Intelligence System

> An AI-powered platform for multi-document question answering, semantic search, and enterprise knowledge management.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.68-red.svg)](https://streamlit.io)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://mysql.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.5-purple.svg)](https://trychroma.com)
[![Gemini](https://img.shields.io/badge/Gemini-API-yellow.svg)](https://ai.google.dev)

---

## 📋 What It Does

EKIS lets you upload documents (PDF, DOCX, TXT), ask natural language questions across them, and receive AI-generated answers with exact source citations — including the document name and page number.

**Key capabilities:**
- Ask questions across multiple documents simultaneously
- Get answers grounded in your documents with page-level citations
- Generate executive, general, or technical summaries of any document
- Compare findings and methodologies across multiple research papers
- Maintain conversation history with follow-up question support
- Organise documents into workspaces with role-based access control

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                        │
│  Login │ Workspaces │ Documents │ Chat │ Compare │ History  │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP (REST API)
┌───────────────────────▼─────────────────────────────────────┐
│                    FastAPI Backend                           │
│                                                             │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │  Auth (JWT) │  │  RAG Pipeline│  │  Document Pipeline │ │
│  └─────────────┘  └──────┬───────┘  └─────────┬──────────┘ │
│                          │                     │            │
│               ┌──────────▼──────────┐          │            │
│               │  Gemini 3.5 Flash   │          │            │
│               │  (Answer generation)│          │            │
│               └─────────────────────┘          │            │
└──────────────────────────────────────────────┬─┴────────────┘
                                               │
        ┌──────────────────────────────────────┼──────────────┐
        │                                      │              │
┌───────▼──────┐  ┌─────────────────┐  ┌──────▼─────────────┐
│    MySQL     │  │    ChromaDB     │  │  Sentence          │
│  (Metadata)  │  │  (Vectors)      │  │  Transformers      │
│  7 tables    │  │  Semantic search│  │  all-MiniLM-L6-v2  │
└──────────────┘  └─────────────────┘  └────────────────────┘
```

### RAG Pipeline Flow

```
User Question
     │
     ▼
Embed question (Sentence Transformers → 384-dim vector)
     │
     ▼
Semantic search in ChromaDB (filtered by workspace)
     │
     ▼
Retrieve top-k most relevant chunks with page citations
     │
     ▼
Build prompt: [system role] + [context chunks] + [conversation history] + [question]
     │
     ▼
Gemini API → Grounded answer with inline citations
     │
     ▼
Save to MySQL (conversation + message + sources JSON)
     │
     ▼
Return to user with [filename, page N] citations
```

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | Streamlit 1.68 | Interactive web UI |
| **Backend** | FastAPI 0.165 + Uvicorn | REST API, async request handling |
| **Database** | MySQL 8.0 + SQLAlchemy 2.1 | Relational data, metadata storage |
| **Migrations** | Alembic | Schema version control |
| **Embeddings** | Sentence Transformers (`all-MiniLM-L6-v2`) | 384-dim semantic vectors |
| **Vector Store** | ChromaDB 1.5 | Similarity search with metadata filtering |
| **LLM** | Google Gemini 3.5 Flash Lite | Answer generation |
| **Auth** | JWT (python-jose) + bcrypt (passlib) | Stateless authentication |
| **PDF** | PyMuPDF 2.2 | Page-level text extraction |
| **DOCX** | python-docx 1.2 | Paragraph + table extraction |
| **Containers** | Docker + Docker Compose | Deployment |

---

## 🚀 Quick Start (Local)

### Prerequisites
- Python 3.11+
- MySQL 8.0 (or MariaDB 10.4+)
- A [Google Gemini API key](https://aistudio.google.com/app/apikey)

### 1. Clone and set up

```bash
git clone https://github.com/YOUR_USERNAME/ekis.git
cd ekis
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:
```
DB_PASSWORD=your_mysql_password
GEMINI_API_KEY=your_gemini_api_key
```

### 3. Set up the database

```sql
-- In MySQL:
CREATE DATABASE ekis_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'ekis_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON ekis_db.* TO 'ekis_user'@'localhost';
```

```bash
cd backend
alembic upgrade head
```

### 4. Start the backend

```bash
cd backend
uvicorn app.main:app --reload
# API docs: http://localhost:8000/api/docs
```

### 5. Start the frontend

```bash
cd frontend
streamlit run app.py
# UI: http://localhost:8501
```

---

## 🐳 Quick Start (Docker)

```bash
# Copy and configure
cp .env.docker .env.docker.local
# Edit .env.docker.local — add your GEMINI_API_KEY

# Build and start all services
docker compose up --build

# Access:
#   Frontend: http://localhost:8501
#   API docs: http://localhost:8000/api/docs
```

---

## 📁 Project Structure

```
ekis/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # auth, users, workspaces, documents, conversations
│   │   ├── core/               # config (Pydantic-Settings), security (JWT + bcrypt)
│   │   ├── db/                 # SQLAlchemy engine, session factory
│   │   ├── models/             # ORM: User, Workspace, Document, Chunk, Conversation, Message
│   │   ├── schemas/            # Pydantic request/response shapes
│   │   └── services/           # extraction, chunking, embeddings, vector_store, gemini, search
│   ├── alembic/                # database migrations
│   └── Dockerfile
├── frontend/
│   ├── app.py                  # Streamlit entry point + navigation
│   ├── pages/                  # login, workspaces, documents, chat, compare, history, users
│   ├── utils/                  # api.py (HTTP client), helpers.py (UI utilities)
│   └── Dockerfile
├── data/
│   ├── uploads/                # uploaded files (git-ignored)
│   ├── processed/              # intermediate files (git-ignored)
│   └── vector_store/           # ChromaDB persistence (git-ignored)
├── docs/
│   └── PROGRESS.md             # development progress tracker
├── scripts/                    # test and utility scripts
├── docker-compose.yml
├── .env.example                # environment variable template
└── requirements.txt
```

---

## 🔌 API Reference

Full interactive documentation available at `http://localhost:8000/api/docs` (Swagger UI).

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/v1/auth/register` | No | Create account |
| POST | `/api/v1/auth/login` | No | Get JWT token |
| GET | `/api/v1/auth/me` | Yes | Current user |
| POST | `/api/v1/workspaces` | Yes | Create workspace |
| GET | `/api/v1/workspaces` | Yes | List workspaces |
| POST | `/api/v1/documents/upload` | Yes | Upload + process document |
| GET | `/api/v1/documents` | Yes | List documents |
| POST | `/api/v1/query` | Yes | RAG question answering |
| POST | `/api/v1/documents/{id}/summary` | Yes | AI document summary |
| POST | `/api/v1/workspaces/{id}/compare` | Yes | Compare documents |
| GET | `/api/v1/conversations` | Yes | List conversations |
| GET | `/api/v1/conversations/{id}` | Yes | Full conversation history |

---

## 🔒 Security

- Passwords hashed with **bcrypt** (cost factor 12) — never stored in plain text
- **JWT tokens** signed with HS256 — stateless, expire after 30 minutes
- **Role-based access control** — admin / manager / viewer roles
- **Document permissions** — users can only access workspaces they own or are members of
- **API keys in environment variables** — never committed to source control
- **Dedicated database user** — `ekis_user` has only the permissions it needs
- **Input validation** — all request bodies validated by Pydantic schemas
- **File type validation** — only PDF, DOCX, TXT accepted; content validated by extension and size

---

## 🧪 Testing

```bash
# Run all test scripts sequentially
python scripts/test_api.py          # Phase 1: 13 API endpoint tests
python scripts/test_extraction.py   # Phase 3: 31 extraction + chunking tests
python scripts/test_embeddings.py   # Phase 4: 35 embedding + vector store tests
python scripts/test_rag.py          # Phase 5: 33 full RAG pipeline tests
```

**Total: 112 tests across all phases.**

---

## 📖 Key Design Decisions

**Why ChromaDB over FAISS?**
ChromaDB is a full database — it persists to disk, stores metadata alongside vectors, and supports filtered queries. FAISS is a pure search index with no persistence or metadata support.

**Why one ChromaDB collection for all workspaces?**
Filtering by `workspace_id` metadata at query time is more efficient than managing separate collections per workspace (which requires dynamic creation/deletion).

**Why overlapping chunks?**
A sentence that falls at a chunk boundary is fully represented in both adjacent chunks. This prevents important context from being lost when the retrieval boundary happens to cut through a key sentence.

**Why Sentence Transformers over OpenAI embeddings?**
`all-MiniLM-L6-v2` runs entirely locally — no external API calls, no cost, no data leaving the machine. It produces 384-dimensional vectors that are fast to generate and compare.

**Why synchronous processing on upload?**
For this portfolio project, processing happens synchronously so the upload endpoint returns a fully processed document. In production, this would be a background task (Celery/FastAPI BackgroundTasks) so the user gets an immediate response while embedding runs in the background.

---

## 👨‍💻 Author

Built as a portfolio project demonstrating full-stack AI application development with Python, FastAPI, MySQL, ChromaDB, Sentence Transformers, and the Gemini API.
