import re
import streamlit as st
import streamlit.components.v1 as components


def _parse_flashcards(text: str) -> list:
    """Parse LLM output into a list of {q, a} dicts."""
    cards = []

    # Primary format: ---FLASHCARD--- ... ---END---
    pattern = r'---FLASHCARD---\s*Q:\s*(.*?)\s*A:\s*(.*?)\s*---END---'
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)

    if matches:
        for q, a in matches:
            cards.append({"q": q.strip(), "a": a.strip()})
        return cards

    # Fallback: plain Q: / A: pairs
    lines = text.split('\n')
    q = a = None
    for line in lines:
        line = line.strip()
        if re.match(r'^Q\s*:', line, re.IGNORECASE):
            if q and a:
                cards.append({"q": q, "a": a})
            q = re.sub(r'^Q\s*:\s*', '', line, flags=re.IGNORECASE).strip()
            a = None
        elif re.match(r'^A\s*:', line, re.IGNORECASE) and q:
            a = re.sub(r'^A\s*:\s*', '', line, flags=re.IGNORECASE).strip()

    if q and a:
        cards.append({"q": q, "a": a})

    return cards


def render_flashcards(text: str):
    """Render interactive 3-D flip flashcards using HTML/CSS/JS."""
    cards = _parse_flashcards(text)

    if not cards:
        st.warning("⚠️ Could not parse flashcards. Showing raw output.")
        st.markdown(text)
        return

    st.markdown(
        f"<p style='color:#888;font-size:13px;'>🃏 {len(cards)} flashcards generated &nbsp;·&nbsp; "
        "<em>Click any card to flip</em></p>",
        unsafe_allow_html=True,
    )

    # Build card HTML safely
    cards_html_blocks = []
    for i, card in enumerate(cards):
        q = card["q"].replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        a = card["a"].replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        cards_html_blocks.append(f"""
        <div class="fc-wrap" onclick="this.querySelector('.fc-inner').classList.toggle('flipped')">
          <div class="fc-inner">
            <div class="fc-face fc-front">
              <span class="fc-num">#{i + 1}</span>
              <div class="fc-label">Question</div>
              <div class="fc-text">{q}</div>
            </div>
            <div class="fc-face fc-back">
              <span class="fc-num">#{i + 1}</span>
              <div class="fc-label">Answer</div>
              <div class="fc-text">{a}</div>
            </div>
          </div>
        </div>""")

    all_cards = "\n".join(cards_html_blocks)

    html = f"""<!DOCTYPE html>
<html>
<head>
<style>
  body {{ margin: 0; background: transparent; font-family: 'Inter', sans-serif; }}
  .fc-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 18px;
    padding: 4px;
  }}
  .fc-wrap {{
    perspective: 1000px;
    height: 200px;
    cursor: pointer;
    user-select: none;
  }}
  .fc-inner {{
    position: relative;
    width: 100%;
    height: 100%;
    transform-style: preserve-3d;
    transition: transform 0.55s cubic-bezier(0.4, 0.2, 0.2, 1);
  }}
  .fc-inner.flipped {{ transform: rotateY(180deg); }}
  .fc-face {{
    position: absolute;
    inset: 0;
    backface-visibility: hidden;
    border-radius: 14px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 20px 22px;
    box-sizing: border-box;
    text-align: center;
  }}
  .fc-front {{
    background: linear-gradient(145deg, #141414, #1e1e1e);
    border: 1px solid #2e2e2e;
  }}
  .fc-back {{
    background: linear-gradient(145deg, #0f141f, #141e2a);
    border: 1px solid #1e2e3e;
    transform: rotateY(180deg);
  }}
  .fc-num {{
    position: absolute;
    top: 10px;
    right: 14px;
    font-size: 10px;
    color: #444;
    letter-spacing: 0.5px;
  }}
  .fc-label {{
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: #555;
    margin-bottom: 10px;
  }}
  .fc-text {{
    font-size: 13px;
    line-height: 1.6;
    color: #d8d8d8;
    font-weight: 400;
  }}
  .fc-front .fc-label {{ color: #888; }}
  .fc-back  .fc-label {{ color: #5a8fc9; }}
</style>
</head>
<body>
  <div class="fc-grid">
    {all_cards}
  </div>
</body>
</html>"""

    rows = (len(cards) + 2) // 3  # approx rows at 3 cols
    height = max(280, rows * 230 + 40)
    components.html(html, height=height, scrolling=True)
