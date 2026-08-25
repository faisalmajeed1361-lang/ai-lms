"""
OpenRouter Service

Purpose:
Connect ALI with OpenRouter AI.
"""

from typing import Any

import requests
from django.conf import settings


class OpenRouterError(Exception):
    """Custom exception for OpenRouter errors."""
    pass


def generate_ali_response(
    *,
    system_prompt: str,
    user_message: str,
) -> str:
    """
    Send message to OpenRouter and return AI response.
    """

    api_key = settings.OPENROUTER_API_KEY

    if not api_key:
        raise OpenRouterError(
            "OPENROUTER_API_KEY not found in settings."
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://127.0.0.1:8000",
        "X-Title": "AI LMS - ALI",
    }

    payload: dict[str, Any] = {
        "model": "openrouter/free",
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ],
        "temperature": 0.7,
        "max_tokens": 1000,
    }

    try:
        response = requests.post(
            settings.OPENROUTER_API_URL,
            headers=headers,
            json=payload,
            timeout=60,
        )

    except requests.RequestException as exc:
        raise OpenRouterError(
            "Unable to connect to OpenRouter."
        ) from exc

    if response.status_code != 200:
        raise OpenRouterError(
            f"OpenRouter Error: {response.text}"
        )

    data = response.json()

    try:
        return (
            data["choices"][0]["message"]["content"]
            .strip()
        )

    except (KeyError, IndexError):
        raise OpenRouterError(
            "Invalid response received from OpenRouter."
        )