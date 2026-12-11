"""Gemini AI client wrapper."""
import httpx
from app.core.config import settings


class GeminiClient:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.AI_MODEL

    async def generate(self, system_prompt: str, user_message: str) -> str:
        if not self.api_key:
            return "AI features are not configured. Please set GEMINI_API_KEY in your environment."

        url = f"{self.BASE_URL}/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_prompt}\n\nUser: {user_message}"}],
                }
            ],
            "generationConfig": {
                "maxOutputTokens": settings.AI_MAX_TOKENS,
                "temperature": 0.3,
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError("No response from AI model")

        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise ValueError("Empty response from AI model")

        return parts[0].get("text", "").strip()
