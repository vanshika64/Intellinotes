import fitz  # PyMuPDF
import re
from typing import List, Dict


def extract_text(pdf_bytes: bytes) -> str:
    """Extract and clean text from PDF bytes."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = []

    for page in doc:
        text = page.get_text("text")
        cleaned = _clean_text(text)
        if cleaned.strip():
            full_text.append(cleaned)

    doc.close()
    return "\n\n".join(full_text)


def _clean_text(text: str) -> str:
    """Remove PDF extraction artifacts and noise."""
    # Remove standalone page numbers
    text = re.sub(r'^\s*\d+\s*$', '', text, flags=re.MULTILINE)
    # Fix hyphenated line breaks (e.g., "infor-\nmation" → "information")
    text = re.sub(r'-\n(\w)', r'\1', text)
    # Merge lines that are mid-sentence (lowercase → lowercase)
    text = re.sub(r'(?<=[a-z,])\n(?=[a-z])', ' ', text)
    # Remove excessive blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Remove common PDF header/footer patterns
    text = re.sub(r'(Page \d+ of \d+|©.{0,60}|www\.\S+)', '', text)
    return text.strip()


def chunk_text(
    text: str,
    chunk_size: int = 1500,
    overlap: int = 200
) -> List[str]:
    """Split text into overlapping chunks, breaking on sentence boundaries."""
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # Try to break at a sentence boundary in the last 300 chars
        if end < text_len:
            sentence_end = max(
                text.rfind('. ', end - 300, end),
                text.rfind('.\n', end - 300, end),
                text.rfind('? ', end - 300, end),
                text.rfind('! ', end - 300, end),
            )
            if sentence_end > start:
                end = sentence_end + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap if end < text_len else text_len

    return chunks


def get_pdf_stats(text: str, chunks: List[str]) -> Dict[str, int]:
    """Return word/sentence/chunk counts for display."""
    words = len(text.split())
    sentences = len(re.findall(r'[.!?]+', text))
    return {
        "words": words,
        "sentences": sentences,
        "chunks": len(chunks),
        "chars": len(text),
    }
