def build_prompt(
    context: str,
    task_type: str,
    difficulty: str,
    exam_type: str,
    question: str = "",
    flashcard_count: int = 10,
) -> str:
    """
    Build the full study prompt that is sent to the LLM.

    Args:
        context:         Relevant text chunks retrieved from the PDF via FAISS.
        task_type:       One of summary | flashcards | quiz | deep_explanation | doubts
        difficulty:      Easy | Medium | Hard
        exam_type:       JEE | NEET | UPSC | General | etc.
        question:        (doubts mode only) The student's specific question.
        flashcard_count: (flashcards mode only) Number of cards to generate.
    """
    base = f"""You are an advanced AI Study Assistant. Analyze the extracted PDF text below and generate structured learning output.

=== EXTRACTED CONTEXT ===
{context}
=== END CONTEXT ===

DIFFICULTY LEVEL: {difficulty}
TARGET EXAM / GOAL: {exam_type}

CORE RULES:
1. Base answers ONLY on the provided context — do not introduce external knowledge.
2. Ignore fragmented sentences, page numbers, or PDF formatting artifacts.
3. Difficulty adjustments:
   - Easy: Focus on definitions and core understanding.
   - Medium: Balance concepts with application examples.
   - Hard: Emphasize edge cases, complex relationships, and deep application.
4. Use rich Markdown: bold key terms, use tables, code blocks where relevant.
5. Return ONLY the requested format — no introductory or closing filler.

"""

    tasks = {
        "summary": """\
TASK: Generate a comprehensive study summary with this EXACT structure:

# 📚 [Title — infer from context]

## Executive Summary
[Exactly 2 sentences capturing the essence of the entire document]

## Core Concepts
[6-8 bullet points, each opening with a **bolded key term** followed by a concise explanation]

## Key Relationships & Mechanisms
[2-3 bullet points explaining how the core concepts interact or depend on each other]

## Glossary
| Term | Definition |
|------|------------|
[5 most important terms with precise one-line definitions drawn from the text]

## Quick Takeaways
[3 memorable one-liners a student should remember after reading this]
""",

        "flashcards": f"""\
TASK: Generate {flashcard_count} {difficulty.lower()}-level flashcards.
Focus on *why* and *how*, not simple memorization.

Output EXACTLY {flashcard_count} cards, each in this format — no deviations:

---FLASHCARD---
Q: [Conceptual or applied question — avoid trivial recall]
A: [Clear, complete answer in 1-3 sentences. Bold the core term.]
---END---

""",

        "quiz": f"""\
TASK: Generate a 10-question multiple-choice quiz optimized for {exam_type}.

Output EXACTLY 10 questions, each in this format — no deviations:

---QUESTION---
[Question number]. [Question text — precise and unambiguous]
A) [Option A]
B) [Option B]
C) [Option C]
D) [Option D]
ANSWER: [Single letter: A, B, C, or D]
EXPLANATION: [One sentence explaining why this answer is correct]
---END---

""",

        "deep_explanation": """\
TASK: Use the Feynman Technique to deeply explain the key concept from this text.

# 🧠 Deep Explanation: [Main Topic]

## Step 1 — The Simple Version
[Explain as if to a curious 12-year-old. No jargon. Pure intuition.]

## Step 2 — Building the Foundation
[Introduce the 3-4 essential terms needed to understand the concept. Define each clearly.]

## Step 3 — The Actual Mechanism
[Now explain the full concept with proper technical language and detail.]

## Step 4 — Real-World Analogy
> 💡 **Analogy:** [One concrete, vivid analogy that maps the concept to everyday life]

## Step 5 — Edge Cases & Nuances
[What makes this concept tricky, surprising, or frequently misunderstood?]

## Step 6 — Why This Matters
[2-3 sentences on the practical significance and real applications]
""",

        "doubts": f"""\
TASK: A student is reading this material and has the following question. Answer it clearly and thoroughly.

STUDENT QUESTION:
{question if question.strip() else "What is the most important concept in this material?"}

Structure your answer EXACTLY as:

## 💬 Answer
[Direct, complete answer to the question in 3-6 sentences. Be precise. Bold key terms.]

## 🔍 Deeper Context
[Expand on the answer — explain the underlying mechanism, relevant details, or why it works this way, using the provided context.]

## 💡 Analogy / Example
[One concrete real-world analogy or example that makes this crystal clear. If not applicable, skip this section.]

## 📌 Key Point to Remember
[One memorable sentence that captures the essence of the answer.]

## 🔗 Related Concepts from this Material
[2-3 bullet points listing related ideas from the text that connect to this question]
""",
    }

    task_block = tasks.get(task_type, tasks["summary"])
    return base + task_block + "\nOUTPUT:\n"
