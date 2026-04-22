from openai import OpenAI
from typing import Generator

LLM_MODEL = "meta/llama-3.3-70b-instruct"

_SYSTEM_PROMPT = (
    "You are IntelliNotes, an advanced AI study assistant. "
    "Generate precise, richly formatted educational content in Markdown. "
    "Bold every key term on first use. Never add conversational filler or disclaimers. "
    "Return ONLY the requested format and nothing else."
)


def _get_client(api_key: str) -> OpenAI:
    return OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )


def stream_study_content(
    prompt: str,
    api_key: str,
) -> Generator[str, None, None]:
    """Yield response tokens from NVIDIA Llama 3.3 70B (streaming)."""
    client = _get_client(api_key)

    stream = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        temperature=0.4,
        top_p=0.9,
        max_tokens=4096,
        stream=True,
    )

    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            yield content


def generate_study_content(prompt: str, api_key: str) -> str:
    """Non-streaming wrapper — returns the full response string."""
    return "".join(stream_study_content(prompt, api_key))
