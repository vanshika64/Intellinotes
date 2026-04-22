# IntelliNotes — AI Study Assistant

A full-stack AI-powered study assistant that analyzes PDF text and generates structured learning outputs (summaries, flashcards, quizzes, deep explanations, and doubt clarifications) using NVIDIA's LLM and embedding APIs.

---

## User Review Required

> [!IMPORTANT]
> The stack below uses **Python (FastAPI) + Streamlit** — consistent with your previous AI Bug Fixer project. If you prefer a different frontend (React, Next.js), please let me know before I start.

> [!IMPORTANT]
> The NVIDIA API key from your `.env` will be reused. Confirm if you want a **new key** or to share the existing one: `nvapi-Q_lxNYT...`.

> [!WARNING]
> The embedding model in the prompt is `nvidia/llama-3.2-nemoretriever-300m-embed-v1`. This is different from the `all-MiniLM-L6-v2` used in AI Bug Fixer. It requires NVIDIA API calls (not local). I'll use this model for RAG chunk retrieval.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                     STREAMLIT FRONTEND                  │
│  PDF Upload → Task Selector → Difficulty → Exam Type    │
│         ↓                                               │
│  Animated Output Renderer (flashcards, quiz, summary)   │
└──────────────────┬──────────────────────────────────────┘
                   │ REST API
┌──────────────────▼──────────────────────────────────────┐
│               FASTAPI BACKEND                           │
│                                                         │
│  /upload-pdf   → PDF extraction + chunking              │
│  /generate     → LLM task generation                    │
│  /embed        → NVIDIA NemoRetriever embeddings        │
│                                                         │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────┐ │
│  │ PDF Parser │  │ FAISS Vector │  │  Prompt Engine  │ │
│  │ (PyMuPDF) │  │ Store        │  │  (Jinja2-based) │ │
│  └────────────┘  └──────────────┘  └─────────────────┘ │
└──────────────────┬──────────────────────────────────────┘
                   │ NVIDIA API
┌──────────────────▼──────────────────────────────────────┐
│          NVIDIA AI Foundation APIs                      │
│  LLM:       mistralai/devstral-2-123b (or configurable) │
│  Embedder:  nvidia/llama-3.2-nemoretriever-300m-embed   │
└─────────────────────────────────────────────────────────┘
```

---

## Proposed Changes

### Backend (FastAPI)

#### [NEW] `backend/main.py`
- FastAPI app entry point
- CORS configuration
- Route registration

#### [NEW] `backend/routers/pdf_router.py`
- `POST /upload-pdf` — Accepts PDF file, extracts text using PyMuPDF, chunks it, embeds with NVIDIA NemoRetriever, stores in FAISS index
- Returns `session_id` and metadata (page count, word count)

#### [NEW] `backend/routers/generate_router.py`
- `POST /generate` — Accepts `{session_id, task_type, difficulty, exam_type, query?}`
- Retrieves relevant chunks from FAISS using NVIDIA embeddings
- Builds dynamic prompt from `prompts/study_prompt.py`
- Calls NVIDIA LLM API and streams response

#### [NEW] `backend/services/pdf_service.py`
- PDF text extraction (PyMuPDF / `fitz`)
- Noise reduction: removes headers, footers, page numbers
- Smart chunking: sentence-aware, ~512 token chunks with 50-token overlap

#### [NEW] `backend/services/embedding_service.py`
- Wraps NVIDIA NemoRetriever API (`nvidia/llama-3.2-nemoretriever-300m-embed-v1`)
- Batch embedding with retry logic
- FAISS index management (create, save, load, search)

#### [NEW] `backend/services/llm_service.py`
- Wraps NVIDIA LLM API (OpenAI-compatible client)
- Handles streaming responses
- Task-aware prompt construction

#### [NEW] `backend/prompts/study_prompt.py`
- Contains the full structured prompt template from the user's request
- Dynamically fills `{context}`, `{task_type}`, `{difficulty}`, `{exam_type}`
- Separate sub-templates per task type

#### [NEW] `backend/models/schemas.py`
- Pydantic models: `UploadResponse`, `GenerateRequest`, `GenerateResponse`

---

### Frontend (Streamlit)

#### [NEW] `frontend/app.py`
Main Streamlit UI with the following pages:

**Page 1 — Upload & Configure**
- Drag-and-drop PDF uploader
- Session state management
- Progress bar during embedding
- Shows extracted text preview

**Page 2 — Study Mode**
- Task selector: `Summary | Flashcards | Quiz | Deep Explanation | Doubts`
- Difficulty: `Easy | Medium | Hard`
- Exam/Goal: `UPSC | JEE | NEET | CAT | Custom`
- "Generate" button → calls backend

**Page 3 — Output Renderer**
- **Flashcards**: Interactive flip-card UI (Streamlit components + HTML/CSS)
- **Quiz**: MCQ with expandable answer reveal, score tracker
- **Summary**: Styled card layout with glossary section
- **Deep Explanation**: Feynman-style step-by-step with analogies highlighted
- **Doubts**: Accordion-style FAQ cards

#### [NEW] `frontend/components/flashcard.py`
- Custom HTML component for animated 3D flip flashcards

#### [NEW] `frontend/components/quiz.py`
- Interactive MCQ with score tracking

#### [NEW] `frontend/style.css`
- Dark CRED-inspired theme (consistent with your portfolio aesthetic)
- Monochrome premium palette

---

### Configuration

#### [NEW] `.env`
```
NVIDIA_API_KEY=nvapi-...
LLM_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=mistralai/devstral-2-123b-instruct-2512
EMBED_MODEL=nvidia/llama-3.2-nemoretriever-300m-embed-v1
FAISS_INDEX_PATH=./data/faiss_sessions/
API_HOST=0.0.0.0
API_PORT=8000
STREAMLIT_PORT=8501
```

#### [NEW] `requirements.txt`
```
fastapi uvicorn
streamlit
pymupdf
openai
faiss-cpu
numpy
python-multipart
pydantic
python-dotenv
tiktoken
```

#### [NEW] `docker-compose.yml` *(optional)*
- Backend service on port 8000
- Frontend service on port 8501

#### [NEW] `Makefile`
- `make dev` — starts both backend and frontend concurrently
- `make install` — installs dependencies

---

## Open Questions

> [!IMPORTANT]
> **Q1: LLM Model** — Should I keep `mistralai/devstral-2-123b` (code-focused) or switch to a general-purpose model like `meta/llama-3.3-70b-instruct` which is better for study content? I recommend the Llama model for this use case.

> [!NOTE]
> **Q2: PDF Session Persistence** — Should FAISS indexes persist between app restarts (saved to disk) or be session-only (in-memory, cleared on restart)? Starting with in-memory is simpler.

> [!NOTE]
> **Q3: Streaming** — Should LLM responses stream token-by-token in the UI (more dynamic) or return all at once (simpler)? I recommend streaming for better UX.

---

## Verification Plan

### Automated
- `pytest backend/tests/` — Unit tests for PDF parsing, prompt building, schema validation
- Test each task type with a sample PDF (uploaded as `tests/sample.pdf`)

### Manual
1. Upload a sample PDF → verify chunk count and embedding
2. Run all 5 task types (`summary`, `flashcards`, `quiz`, `deep_explanation`, `doubts`)
3. Test each difficulty level and exam type
4. Verify flashcard flip animation and quiz scoring work correctly
5. Test with a malformed / image-heavy PDF to verify graceful error handling

---

## File Structure (Final)

```
IntelliNotes/
├── backend/
│   ├── main.py
│   ├── routers/
│   │   ├── pdf_router.py
│   │   └── generate_router.py
│   ├── services/
│   │   ├── pdf_service.py
│   │   ├── embedding_service.py
│   │   └── llm_service.py
│   ├── prompts/
│   │   └── study_prompt.py
│   └── models/
│       └── schemas.py
├── frontend/
│   ├── app.py
│   ├── components/
│   │   ├── flashcard.py
│   │   └── quiz.py
│   └── style.css
├── data/
│   └── faiss_sessions/    ← FAISS indexes per upload session
├── tests/
│   ├── sample.pdf
│   └── test_services.py
├── .env
├── requirements.txt
├── Makefile
└── README.md
```
