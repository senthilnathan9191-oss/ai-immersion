from typing import Optional
import httpx
from app.config import GEMINI_API_KEY, LLM_PROVIDER, OPENAI_API_KEY


def active_llm_mode() -> str:
    if LLM_PROVIDER == "mock":
        return "mock"
    if LLM_PROVIDER == "gemini" and GEMINI_API_KEY:
        return "gemini"
    if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
        return "openai"
    if LLM_PROVIDER == "auto":
        if GEMINI_API_KEY:
            return "gemini"
        if OPENAI_API_KEY:
            return "openai"
    return "mock"


def generate_text(system_prompt: str, user_prompt: str) -> Optional[str]:
    """
    Call Gemini or OpenAI if configured in .env; returns None when running in mock mode
    or if an API call fails so callers fall back cleanly to deterministic grounded responses.
    """
    mode = active_llm_mode()
    if mode == "mock":
        return None

    try:
        if mode == "gemini":
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
            )
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2},
            }
            resp = httpx.post(url, json=payload, timeout=20.0)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and "text" in parts[0]:
                    return parts[0]["text"].strip()

        elif mode == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
            payload = {
                "model": "gpt-4o-mini",
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            resp = httpx.post(url, headers=headers, json=payload, timeout=20.0)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices", [])
            if choices:
                return choices[0]["message"]["content"].strip()
    except Exception:
        return None

    return None
