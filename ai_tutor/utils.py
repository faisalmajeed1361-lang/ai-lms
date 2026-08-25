import bleach
import markdown

from django.conf import settings
from openai import OpenAI


ALLOWED_TAGS = [
    "p",
    "br",
    "strong",
    "em",
    "b",
    "i",
    "u",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "blockquote",
    "pre",
    "code",
    "hr",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "a",
]


ALLOWED_ATTRIBUTES = {
    "a": [
        "href",
        "title",
        "target",
        "rel",
    ],
    "code": [
        "class",
    ],
    "pre": [
        "class",
    ],
}


def render_markdown(text):
    """
    AI ke Markdown response ko safe HTML mein convert karta hai.
    """

    if not text:
        return ""

    html = markdown.markdown(
        text,
        extensions=[
            "fenced_code",
            "tables",
            "nl2br",
            "sane_lists",
        ],
    )

    safe_html = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=["http", "https", "mailto"],
        strip=True,
    )

    return safe_html


def get_openrouter_client():
    """
    OpenRouter client create karta hai.
    """

    api_key = getattr(
        settings,
        "OPENROUTER_API_KEY",
        "",
    ).strip()

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY missing hai. "
            ".env file mein API key add karo."
        )

    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )


def generate_ai_text(
    prompt,
    system_prompt=None,
    temperature=0.4,
    max_tokens=1800,
):
    """
    Quiz, Notes, Assignment aur Code Generator ke liye
    simple prompt se AI response generate karta hai.
    """

    if not prompt or not str(prompt).strip():
        raise ValueError("AI prompt empty nahi ho sakta.")

    client = get_openrouter_client()

    messages = []

    if system_prompt:
        messages.append(
            {
                "role": "system",
                "content": str(system_prompt).strip(),
            }
        )

    messages.append(
        {
            "role": "user",
            "content": str(prompt).strip(),
        }
    )

    response = client.chat.completions.create(
        model="openrouter/free",
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    if not response.choices:
        raise ValueError(
            "AI ne koi response choice return nahi ki."
        )

    ai_message = response.choices[0].message.content

    if not ai_message:
        raise ValueError(
            "AI ne empty response return kiya."
        )

    return ai_message.strip()