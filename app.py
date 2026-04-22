"""
IntelliNotes — AI Study Assistant
Streamlit Cloud-ready single-file entry point.
"""
from __future__ import annotations
import time
import streamlit as st

# ── Page config (must be FIRST Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="IntelliNotes — AI Study Assistant",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Service imports ───────────────────────────────────────────────────────────
from services.pdf_service import extract_text, chunk_text, get_pdf_stats
from services.embedding_service import embed_texts, build_faiss_index, search_similar_chunks
from services.llm_service import stream_study_content, generate_study_content
from prompts.study_prompt import build_prompt
from components.flashcard import render_flashcards
from components.quiz import render_quiz

# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL CSS
# ─────────────────────────────────────────────────────────────────────────────
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&display=swap');

html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif !important; }

/* ── Layout ── */
footer { visibility: hidden; }
.stApp { background: #080808; }

section[data-testid="stSidebar"] {
    background: #0c0c0c !important;
    border-right: 1px solid #191919;
}

/* ── Sidebar: logo ── */
.in-logo {
    display: flex; align-items: center; gap: 10px;
    padding: 8px 0 2px;
}
.in-logo-icon {
    font-size: 28px;
    background: linear-gradient(135deg,#fff,#aaa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.in-logo-name {
    font-size: 20px; font-weight: 700; letter-spacing: -0.5px; color: #fff;
}
.in-tagline {
    font-size: 10px; text-transform: uppercase; letter-spacing: 2px;
    color: #3a3a3a; margin-bottom: 20px;
}

/* ── PDF status card ── */
.pdf-card {
    background: #111; border: 1px solid #1e1e1e; border-radius: 12px;
    padding: 14px 16px; margin: 10px 0;
}
.pdf-card .fname {
    font-size: 12px; font-weight: 600; color: #d0d0d0;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    margin-bottom: 10px;
}
.stat-row { display: flex; gap: 8px; }
.stat-item {
    flex: 1; background: #0a0a0a; border: 1px solid #181818;
    border-radius: 8px; padding: 8px 4px; text-align: center;
}
.stat-v { font-size: 15px; font-weight: 700; color: #fff; }
.stat-l { font-size: 9px; text-transform: uppercase; letter-spacing: 1px; color: #4a4a4a; }

/* ── Hero ── */
.hero {
    text-align: center;
    padding: 64px 20px 44px;
    animation: fadeUp 0.6s ease both;
}
.hero-badge {
    display: inline-block;
    background: #0f0f0f; border: 1px solid #222; border-radius: 100px;
    padding: 5px 16px; font-size: 10px; color: #666;
    letter-spacing: 1.5px; text-transform: uppercase; margin-bottom: 22px;
}
.hero-title {
    font-size: 56px; font-weight: 700; letter-spacing: -3px;
    color: #fff; line-height: 1.05; margin-bottom: 14px;
}
.hero-sub {
    font-size: 15px; color: #444; font-weight: 400; max-width: 460px; margin: 0 auto;
}

/* ── Feature cards ── */
.feat-card {
    background: #0d0d0d; border: 1px solid #1a1a1a; border-radius: 14px;
    padding: 26px 20px; text-align: center;
    transition: border-color 0.2s, transform 0.2s;
}
.feat-card:hover { border-color: #2e2e2e; transform: translateY(-3px); }
.feat-icon { font-size: 30px; margin-bottom: 12px; }
.feat-title { font-size: 13px; font-weight: 600; color: #e0e0e0; margin-bottom: 5px; }
.feat-desc { font-size: 11px; color: #3a3a3a; line-height: 1.6; }

/* ── Section heading ── */
.section-label {
    font-size: 10px; text-transform: uppercase; letter-spacing: 2px;
    color: #444; margin-bottom: 14px; margin-top: 4px;
}

/* ── Task mode cards ── */
.task-card {
    background: #0d0d0d; border: 1px solid #1a1a1a; border-radius: 12px;
    padding: 18px 12px; text-align: center;
    transition: border-color 0.15s, background 0.15s;
}
.task-card.active { border-color: #dddddd; background: #131313; }
.task-card:hover:not(.active) { border-color: #2a2a2a; }
.task-icon { font-size: 26px; }
.task-name { font-size: 12px; font-weight: 600; color: #d8d8d8; margin: 6px 0 2px; }
.task-desc { font-size: 10px; color: #3a3a3a; }

/* ── Meta bar ── */
.meta-bar {
    display: flex; align-items: center; gap: 6px;
    font-size: 12px; color: #555; padding: 10px 0;
}
.meta-bar b { color: #ccc; }
.meta-bar .sep { color: #2a2a2a; }

/* ── Output container ── */
.output-wrap {
    background: #0d0d0d; border: 1px solid #1a1a1a; border-radius: 16px;
    padding: 28px 32px; margin-top: 16px;
    animation: fadeUp 0.35s ease both;
}

/* ── Markdown output styles ── */
.output-wrap h1, .output-wrap h2, .output-wrap h3 { color: #ffffff; letter-spacing: -0.5px; }
.output-wrap h1 { font-size: 22px; }
.output-wrap h2 { font-size: 17px; border-bottom: 1px solid #1a1a1a; padding-bottom: 6px; margin-top: 28px; }
.output-wrap h3 { font-size: 14px; color: #c0c0c0; }
.output-wrap p, .output-wrap li { color: #b0b0b0; line-height: 1.8; font-size: 14px; }
.output-wrap strong { color: #ffffff; }
.output-wrap blockquote {
    border-left: 3px solid #2a2a2a; padding-left: 16px; margin-left: 0;
    color: #777; font-style: italic;
}
.output-wrap table { border-collapse: collapse; width: 100%; margin: 16px 0; }
.output-wrap th {
    background: #141414; color: #e0e0e0; font-size: 12px;
    padding: 10px 14px; border: 1px solid #222; text-align: left;
}
.output-wrap td { color: #999; padding: 10px 14px; border: 1px solid #1a1a1a; font-size: 13px; }
.output-wrap code {
    background: #141414; border: 1px solid #222;
    border-radius: 4px; padding: 1px 6px; font-size: 12px; color: #aaa;
}

/* ── Buttons ── */
.stButton > button {
    background: #ffffff !important; color: #000000 !important;
    font-weight: 600 !important; border: none !important;
    border-radius: 9px !important; transition: opacity 0.2s !important;
    font-size: 13px !important;
}
.stButton > button:hover { opacity: 0.82 !important; }
.stButton > button[kind="secondary"] {
    background: #111 !important; color: #888 !important;
    border: 1px solid #222 !important;
}
.stButton > button[kind="secondary"]:hover { color: #fff !important; border-color: #444 !important; }

/* ── File uploader ── */
[data-testid="stFileUploadDropzone"] {
    background: #0d0d0d !important; border: 1px dashed #222 !important;
    border-radius: 10px !important;
}

/* ── Selectbox / Slider ── */
.stSelectbox > div > div { background: #0f0f0f !important; border-color: #222 !important; }
.stSlider [data-testid="stThumbValue"] { color: #fff !important; }

/* ── Progress bar ── */
.stProgress > div > div { background: #ffffff !important; border-radius: 4px !important; }

/* ── HR ── */
hr { border-color: #161616 !important; }

/* ── Chat Q&A bubbles ── */
.chat-q {
    background: #111; border: 1px solid #222; border-radius: 12px 12px 4px 12px;
    padding: 12px 16px; margin: 10px 0 4px auto;
    max-width: 78%; width: fit-content; margin-left: auto;
    font-size: 14px; color: #e0e0e0; font-weight: 500;
}
.chat-q-label {
    font-size: 9px; text-transform: uppercase; letter-spacing: 1.5px;
    color: #444; text-align: right; margin-bottom: 2px;
}
.chat-a {
    background: #0d0d0d; border: 1px solid #1a1a1a; border-radius: 4px 12px 12px 12px;
    padding: 18px 20px; margin: 4px 0 20px 0;
    font-size: 14px; line-height: 1.8; color: #b8b8b8;
    animation: fadeUp 0.3s ease both;
}
.chat-a h2 { font-size: 14px; color: #e8e8e8; margin: 14px 0 6px; border: none !important; padding: 0 !important; }
.chat-a h2:first-child { margin-top: 0; }
.chat-a strong { color: #ffffff; }
.chat-a p { margin: 4px 0; }
.chat-a li { margin: 2px 0; }
.chat-divider { border-color: #131313 !important; margin: 0 !important; }
.chat-input-wrap {
    background: #0d0d0d; border: 1px solid #1e1e1e; border-radius: 14px;
    padding: 18px 20px; margin-top: 16px;
}

/* ── Animations ── */
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(14px); }
    to   { opacity: 1; transform: translateY(0); }
}
</style>
"""


# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
_DEFAULTS = {
    "chunks": [],
    "faiss_index": None,
    "pdf_stats": None,
    "pdf_name": None,
    "raw_text": "",
    "generated_output": None,
    "current_task": "summary",
    "difficulty": "Medium",
    "exam_type": "General",
    "quiz_submitted": False,
    "quiz_user_answers": {},
    "pdf_processed": False,
    # Doubts Q&A chat history: list of {"q": str, "a": str}
    "doubts_history": [],
    # Flashcard count
    "flashcard_count": 10,
}

TASKS = [
    {"id": "summary",         "icon": "📋", "name": "Summary",      "desc": "Executive overview"},
    {"id": "flashcards",      "icon": "🃏", "name": "Flashcards",   "desc": "Flip-card recall"},
    {"id": "quiz",            "icon": "📝", "name": "Quiz",         "desc": "MCQ with scoring"},
    {"id": "deep_explanation","icon": "🧠", "name": "Deep Dive",    "desc": "Feynman technique"},
    {"id": "doubts",          "icon": "❓", "name": "Doubts",       "desc": "Ask anything"},
]

TASK_QUERIES = {
    "summary":         "main concepts key ideas overview",
    "flashcards":      "key terms definitions concepts mechanisms",
    "quiz":            "important facts dates figures relationships",
    "deep_explanation":"detailed mechanism process step by step",
    "doubts":          "common mistakes confusion misconceptions tricky points",
}


def _init_session():
    for k, v in _DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ─────────────────────────────────────────────────────────────────────────────
# API KEY
# ─────────────────────────────────────────────────────────────────────────────
def _get_api_key() -> "str | None":
    try:
        return st.secrets["NVIDIA_API_KEY"] or None
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# PDF PROCESSING
# ─────────────────────────────────────────────────────────────────────────────
def _process_pdf(pdf_bytes: bytes, pdf_name: str, api_key: str) -> bool:
    bar = st.progress(0, text="📄 Extracting text from PDF…")

    raw_text = extract_text(pdf_bytes)
    if not raw_text.strip():
        bar.empty()
        st.error("❌ No extractable text found. This PDF may be image-based (scanned). "
                 "Please use a text-based PDF.")
        return False

    bar.progress(20, text="✂️ Splitting into chunks…")
    chunks = chunk_text(raw_text)
    if not chunks:
        bar.empty()
        st.error("❌ Could not create text chunks.")
        return False

    bar.progress(40, text=f"🔢 Embedding {len(chunks)} chunks via NVIDIA NemoRetriever…")
    try:
        embeddings = embed_texts(chunks, api_key, input_type="passage")
    except Exception as exc:
        bar.empty()
        st.error(f"❌ Embedding failed: {exc}")
        return False

    bar.progress(82, text="🗂️ Building FAISS index…")
    faiss_index = build_faiss_index(embeddings)
    stats = get_pdf_stats(raw_text, chunks)

    # Persist in session state
    st.session_state.chunks = chunks
    st.session_state.faiss_index = faiss_index
    st.session_state.raw_text = raw_text
    st.session_state.pdf_stats = stats
    st.session_state.pdf_name = pdf_name
    st.session_state.pdf_processed = True
    st.session_state.generated_output = None
    st.session_state.quiz_submitted = False
    st.session_state.quiz_user_answers = {}

    bar.progress(100, text="✅ Ready!")
    time.sleep(0.6)
    bar.empty()
    return True


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
def _render_sidebar(api_key: str):
    with st.sidebar:
        # Logo
        st.markdown("""
        <div class="in-logo">
            <span class="in-logo-icon">🧠</span>
            <span class="in-logo-name">IntelliNotes</span>
        </div>
        <div class="in-tagline">AI Study Assistant</div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("<div style='font-size:11px;color:#555;font-weight:600;text-transform:uppercase;"
                    "letter-spacing:1.5px;margin-bottom:8px;'>Study Material</div>",
                    unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Upload PDF",
            type=["pdf"],
            label_visibility="collapsed",
            key="pdf_uploader",
        )

        if uploaded:
            is_new = st.session_state.pdf_name != uploaded.name
            if is_new:
                st.session_state.pdf_processed = False
                with st.spinner(""):
                    ok = _process_pdf(uploaded.read(), uploaded.name, api_key)
                if ok:
                    st.rerun()

        # PDF stats card
        if st.session_state.pdf_processed and st.session_state.pdf_stats:
            s = st.session_state.pdf_stats
            st.markdown(f"""
            <div class="pdf-card">
                <div class="fname">📄 {st.session_state.pdf_name}</div>
                <div class="stat-row">
                    <div class="stat-item">
                        <div class="stat-v">{s['words']:,}</div>
                        <div class="stat-l">Words</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-v">{s['chunks']}</div>
                        <div class="stat-l">Chunks</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-v">{s['sentences']}</div>
                        <div class="stat-l">Sentences</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # Settings — only visible when a PDF is loaded
        if st.session_state.pdf_processed:
            st.markdown("<div style='font-size:11px;color:#555;font-weight:600;"
                        "text-transform:uppercase;letter-spacing:1.5px;margin-bottom:8px;'>"
                        "Settings</div>", unsafe_allow_html=True)

            diff = st.select_slider(
                "Difficulty",
                options=["Easy", "Medium", "Hard"],
                value=st.session_state.difficulty,
                key="diff_slider",
            )
            st.session_state.difficulty = diff

            exam_opts = ["General", "JEE", "NEET", "UPSC", "CAT", "GATE", "Custom"]
            exam = st.selectbox(
                "Exam / Goal",
                options=exam_opts,
                index=exam_opts.index(st.session_state.exam_type)
                if st.session_state.exam_type in exam_opts else 0,
                key="exam_box",
            )
            if exam == "Custom":
                custom = st.text_input("Enter your exam / goal", placeholder="e.g. IELTS, CFA, SAT")
                if custom.strip():
                    st.session_state.exam_type = custom.strip()
            else:
                st.session_state.exam_type = exam

            # Flashcard count (only show when flashcards mode is active)
            if st.session_state.current_task == "flashcards":
                st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
                fc = st.slider(
                    "Number of Flashcards",
                    min_value=5,
                    max_value=30,
                    value=st.session_state.flashcard_count,
                    step=5,
                    key="fc_slider",
                )
                st.session_state.flashcard_count = fc

            st.markdown("---")

        # Footer
        st.markdown("""
        <div style='color:#2a2a2a;font-size:10px;text-align:center;padding-top:4px;'>
            NVIDIA NemoRetriever 300M<br>Llama 3.3 70B Instruct
        </div>
        """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# OUTPUT RENDERER
# ─────────────────────────────────────────────────────────────────────────────
def _render_output(output: str, task: str):
    st.markdown('<div class="output-wrap">', unsafe_allow_html=True)

    if task == "flashcards":
        render_flashcards(output)
    elif task == "quiz":
        render_quiz(output)
    else:
        st.markdown(output)

    st.markdown('</div>', unsafe_allow_html=True)

    # Download button
    fname = (st.session_state.pdf_name or "notes").replace(" ", "_")
    col1, col2, col3 = st.columns([3, 1.4, 3])
    with col2:
        st.download_button(
            "⬇️  Download",
            data=output,
            file_name=f"intellinotes_{task}_{fname}.md",
            mime="text/markdown",
            use_container_width=True,
        )


# ─────────────────────────────────────────────────────────────────────────────
# STANDARD GENERATE PANEL  (summary / flashcards / quiz / deep_explanation)
# ─────────────────────────────────────────────────────────────────────────────
def _render_generate_panel(api_key: str, cur_task_id: str, cur_task: dict):
    left, right = st.columns([5, 1])
    with left:
        st.markdown(
            f'<div class="meta-bar">'
            f'{cur_task["icon"]} <b>{cur_task["name"]}</b>'
            f'<span class="sep">·</span>Difficulty: <b>{st.session_state.difficulty}</b>'
            f'<span class="sep">·</span>Target: <b>{st.session_state.exam_type}</b>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with right:
        generate = st.button("⚡ Generate", use_container_width=True, type="primary", key="gen_btn")

    if generate:
        st.session_state.generated_output = None
        st.session_state.quiz_submitted = False
        st.session_state.quiz_user_answers = {}

        with st.spinner("🔍 Retrieving relevant context via FAISS…"):
            try:
                context = search_similar_chunks(
                    query=TASK_QUERIES.get(cur_task_id, "main concepts"),
                    index=st.session_state.faiss_index,
                    chunks=st.session_state.chunks,
                    api_key=api_key,
                    k=8,
                )
            except Exception as exc:
                st.error(f"❌ Context retrieval failed: {exc}")
                return

        prompt = build_prompt(
            context=context,
            task_type=cur_task_id,
            difficulty=st.session_state.difficulty,
            exam_type=st.session_state.exam_type,
            flashcard_count=st.session_state.flashcard_count,
        )

        try:
            if cur_task_id in ("flashcards", "quiz"):
                with st.spinner(f"⚡ Generating {cur_task['name']} with Llama 3.3 70B…"):
                    full_output = generate_study_content(prompt, api_key)
            else:
                st.markdown(
                    '<div class="section-label" style="margin-top:20px;">Generated Output</div>',
                    unsafe_allow_html=True,
                )
                stream_placeholder = st.empty()
                accumulated = []
                for token in stream_study_content(prompt, api_key):
                    accumulated.append(token)
                    stream_placeholder.markdown("".join(accumulated) + "▋")
                full_output = "".join(accumulated)
                stream_placeholder.empty()

        except Exception as exc:
            st.error(f"❌ Generation failed: {exc}")
            return

        st.session_state.generated_output = full_output
        st.rerun()

    if st.session_state.generated_output:
        st.markdown(
            '<div class="section-label" style="margin-top:20px;">Generated Output</div>',
            unsafe_allow_html=True,
        )
        _render_output(st.session_state.generated_output, cur_task_id)


# ─────────────────────────────────────────────────────────────────────────────
# DOUBTS — Interactive Q&A Chat
# ─────────────────────────────────────────────────────────────────────────────
def _render_doubts_chat(api_key: str):
    """Full chat-style Q&A panel for the Doubts mode."""

    st.markdown(
        '<div class="meta-bar">❓ <b>Doubts</b>'
        '<span class="sep">·</span>Ask anything about this document</div>',
        unsafe_allow_html=True,
    )

    # ── Chat history ──────────────────────────────────────────────────────────
    history = st.session_state.doubts_history
    if history:
        for entry in history:
            # User bubble (right-aligned)
            st.markdown(
                f'<div class="chat-q-label">You</div>'
                f'<div class="chat-q">{entry["q"]}</div>',
                unsafe_allow_html=True,
            )
            # Assistant bubble (left-aligned)
            st.markdown(
                f'<div class="chat-a">{entry["a"]}</div>',
                unsafe_allow_html=True,
            )

        # Clear chat
        col1, col2, col3 = st.columns([5, 1.6, 5])
        with col2:
            if st.button("🗑️  Clear chat", use_container_width=True, type="secondary", key="clear_chat"):
                st.session_state.doubts_history = []
                st.rerun()

        st.markdown("---")

    # ── Input box ─────────────────────────────────────────────────────────────
    st.markdown('<div class="chat-input-wrap">', unsafe_allow_html=True)
    st.markdown(
        '<div style="font-size:11px;color:#555;text-transform:uppercase;'
        'letter-spacing:1.5px;margin-bottom:10px;">Ask a Question</div>',
        unsafe_allow_html=True,
    )

    user_q = st.text_area(
        "Your question",
        placeholder="e.g.  What is the difference between X and Y?\n       Why does Z happen?\n       Can you explain how A works?",
        height=100,
        label_visibility="collapsed",
        key="doubts_question_input",
    )

    col1, col2 = st.columns([5, 1])
    with col2:
        ask_clicked = st.button("Ask →", use_container_width=True, type="primary", key="ask_btn")

    st.markdown("</div>", unsafe_allow_html=True)

    # ── Generate answer ───────────────────────────────────────────────────────
    if ask_clicked:
        q = user_q.strip()
        if not q:
            st.warning("⚠️ Please type a question before clicking Ask.")
            return

        # Use the actual question as the FAISS query (much better retrieval)
        with st.spinner("🔍 Finding relevant context…"):
            try:
                context = search_similar_chunks(
                    query=q,
                    index=st.session_state.faiss_index,
                    chunks=st.session_state.chunks,
                    api_key=api_key,
                    k=6,
                )
            except Exception as exc:
                st.error(f"❌ Context retrieval failed: {exc}")
                return

        prompt = build_prompt(
            context=context,
            task_type="doubts",
            difficulty=st.session_state.difficulty,
            exam_type=st.session_state.exam_type,
            question=q,
        )

        # Stream the answer
        st.markdown(
            f'<div class="chat-q-label">You</div>'
            f'<div class="chat-q">{q}</div>',
            unsafe_allow_html=True,
        )
        answer_placeholder = st.empty()
        accumulated = []
        try:
            for token in stream_study_content(prompt, api_key):
                accumulated.append(token)
                answer_placeholder.markdown(
                    f'<div class="chat-a">{"".join(accumulated)}▋</div>',
                    unsafe_allow_html=True,
                )
        except Exception as exc:
            st.error(f"❌ Generation failed: {exc}")
            return

        full_answer = "".join(accumulated)
        answer_placeholder.empty()

        # Save to history and rerun to clear the input
        st.session_state.doubts_history.append({"q": q, "a": full_answer})
        st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN CONTENT
# ─────────────────────────────────────────────────────────────────────────────
def _render_main(api_key: str):

    # ── Landing / hero state ──────────────────────────────────────────────────
    if not st.session_state.pdf_processed:

        # Title
        st.markdown("""
        <div style="text-align:center;padding:40px 0 28px;">
            <div class="hero-badge">Powered by NVIDIA AI</div>
            <div class="hero-title">Study Smarter,<br>Not Harder.</div>
            <div class="hero-sub">Upload your PDF below to get started.</div>
        </div>
        """, unsafe_allow_html=True)

        # ── Centred upload zone ───────────────────────────────────────────────
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            uploaded_main = st.file_uploader(
                "📄  Drop your PDF here — or click Browse",
                type=["pdf"],
                key="pdf_uploader_main",
            )

        if uploaded_main:
            is_new = st.session_state.pdf_name != uploaded_main.name
            if is_new:
                st.session_state.pdf_processed = False
                _, prog_col, _ = st.columns([1, 2, 1])
                with prog_col:
                    ok = _process_pdf(uploaded_main.read(), uploaded_main.name, api_key)
                if ok:
                    st.rerun()

        st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)

        # Feature cards
        c1, c2, c3 = st.columns(3)
        feats = [
            ("📋 → 🧠", "Instant Summary",
             "Executive overview, core concepts, and glossary from any document."),
            ("🃏 Flip Cards", "Active Recall",
             "Customisable 3D flashcards built around 'why' and 'how'."),
            ("📝 Smart Quiz", "Test Yourself",
             "Exam-targeted MCQ with instant scoring and explanations."),
        ]
        for col, (icon, title, desc) in zip([c1, c2, c3], feats):
            with col:
                st.markdown(f"""
                <div class="feat-card">
                    <div class="feat-icon">{icon}</div>
                    <div class="feat-title">{title}</div>
                    <div class="feat-desc">{desc}</div>
                </div>
                """, unsafe_allow_html=True)
        return

    # ── Task mode selector ────────────────────────────────────────────────────
    st.markdown('<div class="section-label">Select Study Mode</div>', unsafe_allow_html=True)
    cols = st.columns(5)
    for col, task in zip(cols, TASKS):
        with col:
            active = st.session_state.current_task == task["id"]
            st.markdown(
                f'<div class="task-card {"active" if active else ""}">'
                f'<div class="task-icon">{task["icon"]}</div>'
                f'<div class="task-name">{task["name"]}</div>'
                f'<div class="task-desc">{task["desc"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button(
                "✓ Selected" if active else "Select",
                key=f"mode_{task['id']}",
                use_container_width=True,
                type="primary" if active else "secondary",
            ):
                st.session_state.current_task = task["id"]
                st.session_state.generated_output = None
                st.session_state.quiz_submitted = False
                st.session_state.quiz_user_answers = {}
                st.rerun()

    st.markdown("---")

    cur_task_id = st.session_state.current_task
    cur_task = next(t for t in TASKS if t["id"] == cur_task_id)

    # ── Route to doubts Q&A or standard generate ──────────────────────────────
    if cur_task_id == "doubts":
        _render_doubts_chat(api_key)
    else:
        _render_generate_panel(api_key, cur_task_id, cur_task)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
def main():
    _init_session()
    st.markdown(_CSS, unsafe_allow_html=True)

    api_key = _get_api_key()

    if not api_key:
        st.markdown("""
        <div style="text-align:center;padding:60px 20px;">
            <div style="font-size:48px;margin-bottom:16px;">🧠</div>
            <div style="font-size:28px;font-weight:700;color:#fff;letter-spacing:-1px;">IntelliNotes</div>
            <div style="color:#444;margin-top:6px;font-size:14px;">AI Study Assistant</div>
        </div>
        """, unsafe_allow_html=True)

        st.error("⚠️  NVIDIA API key not found. Please configure it to use IntelliNotes.")

        with st.expander("🔑  Setup Instructions"):
            st.markdown("""
**Local development:**
Create `.streamlit/secrets.toml` in the project root:
```toml
NVIDIA_API_KEY = "nvapi-your-key-here"
```

**Streamlit Cloud:**
1. Open your app on [share.streamlit.io](https://share.streamlit.io)
2. Click **⋮ → Settings → Secrets**
3. Paste:
```toml
NVIDIA_API_KEY = "nvapi-your-key-here"
```

Get a free API key at [build.nvidia.com](https://build.nvidia.com) →  
Sign up → *API Keys* → Generate key.
            """)
        return

    _render_sidebar(api_key)
    _render_main(api_key)


if __name__ == "__main__":
    main()
