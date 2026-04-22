import re
import streamlit as st


def _parse_quiz(text: str) -> list:
    """Parse LLM output into a list of question dicts."""
    questions = []

    # Primary: ---QUESTION--- ... ---END--- blocks
    pattern = (
        r'---QUESTION---\s*'
        r'\d+\.\s*(.*?)\n'
        r'A\)\s*(.*?)\n'
        r'B\)\s*(.*?)\n'
        r'C\)\s*(.*?)\n'
        r'D\)\s*(.*?)\n'
        r'ANSWER:\s*([A-D])\s*\n'
        r'EXPLANATION:\s*(.*?)\s*'
        r'---END---'
    )
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)

    if matches:
        for m in matches:
            questions.append({
                "question": m[0].strip(),
                "options": {
                    "A": m[1].strip(),
                    "B": m[2].strip(),
                    "C": m[3].strip(),
                    "D": m[4].strip(),
                },
                "answer": m[5].strip().upper(),
                "explanation": m[6].strip(),
            })
        return questions

    # Fallback: split on numbered questions
    blocks = re.split(r'\n(?=\d+\.)', text.strip())
    for block in blocks:
        lines = [l.strip() for l in block.strip().split('\n') if l.strip()]
        if not lines:
            continue
        q_match = re.match(r'^\d+\.\s*(.*)', lines[0])
        if not q_match:
            continue
        q_text = q_match.group(1).strip()
        opts, answer, explanation = {}, None, ""
        for line in lines[1:]:
            opt = re.match(r'^([A-D])\)\s*(.*)', line)
            if opt:
                opts[opt.group(1)] = opt.group(2).strip()
            ans = re.search(r'(?:ANSWER|Correct Answer)[:\s]*([A-D])', line, re.IGNORECASE)
            if ans:
                answer = ans.group(1).upper()
            exp = re.search(r'EXPLANATION:\s*(.*)', line, re.IGNORECASE)
            if exp:
                explanation = exp.group(1).strip()
        if q_text and len(opts) == 4 and answer:
            questions.append({
                "question": q_text,
                "options": opts,
                "answer": answer,
                "explanation": explanation,
            })

    return questions


def render_quiz(text: str):
    """Render an interactive MCQ quiz with scoring and explanations."""
    questions = _parse_quiz(text)

    if not questions:
        st.warning("⚠️ Could not parse quiz. Showing raw output.")
        st.markdown(text)
        return

    total = len(questions)
    st.markdown(
        f"<p style='color:#888;font-size:13px;'>📝 {total}-question quiz "
        f"&nbsp;·&nbsp; Select one answer per question, then submit.</p>",
        unsafe_allow_html=True,
    )

    # ── Quiz form ───────────────────────────────────────────────────────────
    if "quiz_submitted" not in st.session_state:
        st.session_state.quiz_submitted = False
    if "quiz_user_answers" not in st.session_state:
        st.session_state.quiz_user_answers = {}

    if not st.session_state.quiz_submitted:
        with st.form(key="intellinotes_quiz"):
            for i, q in enumerate(questions):
                st.markdown(
                    f"""<div style="background:#111;border:1px solid #222;border-radius:10px;
                    padding:16px 18px;margin-bottom:4px;">
                    <p style="color:#e0e0e0;font-weight:600;margin:0;font-size:14px;">
                    Q{i+1}. {q['question']}</p></div>""",
                    unsafe_allow_html=True,
                )
                options = [f"{k}) {v}" for k, v in sorted(q["options"].items())]
                st.radio(
                    label=f"q_{i}",
                    options=options,
                    index=None,
                    label_visibility="collapsed",
                    key=f"qans_{i}",
                )
                st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

            submitted = st.form_submit_button(
                "🎯  Submit Quiz", use_container_width=True, type="primary"
            )

        if submitted:
            for i in range(total):
                raw = st.session_state.get(f"qans_{i}")
                if raw:
                    st.session_state.quiz_user_answers[i] = raw[0]
            st.session_state.quiz_submitted = True
            st.rerun()

    # ── Results ─────────────────────────────────────────────────────────────
    else:
        score = 0
        st.markdown("### 📊 Results")

        for i, q in enumerate(questions):
            user_ans = st.session_state.quiz_user_answers.get(i)
            correct = q["answer"]
            is_right = user_ans == correct
            if is_right:
                score += 1

            bg = "#0f1f0f" if is_right else "#1f0f0f"
            border = "#1e3a1e" if is_right else "#3a1e1e"
            icon = "✅" if is_right else "❌"

            st.markdown(
                f"""<div style="background:{bg};border:1px solid {border};
                border-radius:10px;padding:16px 18px;margin-bottom:10px;">
                <p style="color:#e0e0e0;font-weight:600;margin:0 0 6px 0;font-size:14px;">
                {icon} Q{i+1}. {q['question']}</p>
                <p style="color:#aaa;margin:0 0 4px 0;font-size:12px;">
                Your answer: <b>{user_ans or '—'}</b> &nbsp;|&nbsp; Correct: <b>{correct}</b></p>
                <p style="color:#666;margin:0;font-size:12px;">💡 {q['explanation']}</p>
                </div>""",
                unsafe_allow_html=True,
            )

        pct = round(score / total * 100)
        grade_bg = (
            "#0a2a0a" if pct >= 80
            else "#2a1a00" if pct >= 55
            else "#2a0a0a"
        )
        grade_msg = (
            "Excellent! 🎉" if pct >= 80
            else "Good effort! 💪" if pct >= 55
            else "Keep studying! 📚"
        )
        st.markdown(
            f"""<div style="background:{grade_bg};border-radius:14px;padding:28px;
            text-align:center;margin-top:20px;">
            <h2 style="color:#fff;margin:0;letter-spacing:-1px;">{score}/{total}</h2>
            <p style="color:#ccc;margin:8px 0 0 0;font-size:18px;">{pct}% — {grade_msg}</p>
            </div>""",
            unsafe_allow_html=True,
        )

        if st.button("🔄  Retake Quiz", use_container_width=True):
            st.session_state.quiz_submitted = False
            st.session_state.quiz_user_answers = {}
            st.rerun()
