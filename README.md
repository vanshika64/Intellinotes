# IntelliNotes 🧠

**AI-powered study assistant** that turns any PDF into structured learning material.

Built with [Streamlit](https://streamlit.io) · NVIDIA NemoRetriever 300M Embeddings · Llama 3.3 70B

---

## Features

| Mode | Description |
|---|---|
| 📋 **Summary** | Executive overview, core concepts, and glossary |
| 🃏 **Flashcards** | 3D flip-card active recall (10 cards) |
| 📝 **Quiz** | 10-question MCQ with scoring and explanations |
| 🧠 **Deep Dive** | Feynman-technique step-by-step explanation |
| ❓ **Doubts** | 5 common misconceptions with expert clarification |

---

## 🚀 Deploy to Streamlit Cloud (3 steps)

1. **Fork / push** this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app** → select `app.py`
3. Under **Settings → Secrets**, add:

```toml
NVIDIA_API_KEY = "nvapi-your-key-here"
```

Get a free key at [build.nvidia.com](https://build.nvidia.com).

---

## 🖥️ Run Locally

```bash
# 1. Clone
git clone https://github.com/your-username/IntelliNotes.git
cd IntelliNotes

# 2. Install
pip install -r requirements.txt

# 3. Add your key
echo 'NVIDIA_API_KEY = "nvapi-your-key-here"' > .streamlit/secrets.toml

# 4. Run
streamlit run app.py
```

---

## Stack

- **PDF Parsing**: PyMuPDF (`fitz`)
- **Embeddings**: `nvidia/llama-3.2-nemoretriever-300m-embed-v1` via NVIDIA API
- **Vector Search**: FAISS (in-memory, per session)
- **LLM**: `meta/llama-3.3-70b-instruct` via NVIDIA API (streaming)
- **Frontend**: Streamlit + custom CSS (dark CRED-inspired theme)

---

## Project Structure

```
IntelliNotes/
├── app.py                        ← Main entry point (Streamlit Cloud)
├── requirements.txt
├── .streamlit/
│   ├── config.toml               ← Dark theme
│   └── secrets.toml              ← API key (gitignored)
├── services/
│   ├── pdf_service.py            ← PyMuPDF extraction + chunking
│   ├── embedding_service.py      ← NVIDIA NemoRetriever + FAISS
│   └── llm_service.py            ← NVIDIA Llama 3.3 streaming
├── prompts/
│   └── study_prompt.py           ← 5 task prompt templates
└── components/
    ├── flashcard.py              ← 3D flip card HTML component
    └── quiz.py                   ← MCQ quiz with scoring
```