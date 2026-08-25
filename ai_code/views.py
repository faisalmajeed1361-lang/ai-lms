import os

import requests
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .forms import AICodeGeneratorForm
from .models import AICode


OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"


def generate_code_with_ai(
    title,
    programming_language,
    mode,
    user_prompt,
):
    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise Exception(
            "OPENROUTER_API_KEY nahi mili. Apni .env file check karein."
        )

    model_name = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/free",
)

    mode_instructions = {
        "generate": (
            "Generate complete, working and clean code according "
            "to the user's requirement."
        ),
        "explain": (
            "Explain the provided code clearly and step-by-step. "
            "Also include an improved version when useful."
        ),
        "debug": (
            "Find errors in the supplied code, explain the problems, "
            "and provide the complete corrected code."
        ),
        "optimize": (
            "Improve the supplied code for readability, performance, "
            "security and maintainability."
        ),
        "convert": (
            "Convert the supplied code or requirement into the selected "
            "programming language and return complete working code."
        ),
    }

    selected_instruction = mode_instructions.get(
        mode,
        mode_instructions["generate"],
    )

    system_prompt = f"""
You are an expert software engineer and programming instructor.

Selected programming language:
{programming_language}

Selected operation:
{mode}

Main instruction:
{selected_instruction}

Rules:
1. Give a complete and useful response.
2. Return working code whenever code is required.
3. Use the selected programming language.
4. Add useful comments inside the code.
5. Do not leave important sections incomplete.
6. Mention required packages or setup commands when needed.
7. After the code, provide a brief explanation.
8. Clearly identify assumptions.
9. Do not wrap the whole response in unnecessary introductory text.
"""

    complete_user_prompt = f"""
Task title:
{title}

Programming language:
{programming_language}

Mode:
{mode}

User requirement or code:
{user_prompt}
"""

    response = requests.post(
        OPENROUTER_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://127.0.0.1:8000",
            "X-Title": "AI LMS Code Generator",
        },
        json={
            "model": model_name,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": complete_user_prompt,
                },
            ],
            "temperature": 0.25,
            "max_tokens": 4000,
        },
        timeout=120,
    )

    if response.status_code != 200:
        try:
            error_data = response.json()
            error_message = (
                error_data.get("error", {}).get("message")
                or response.text
            )
        except ValueError:
            error_message = response.text

        raise Exception(
            f"OpenRouter Error {response.status_code}: "
            f"{error_message}"
        )

    try:
        response_data = response.json()

        generated_content = response_data[
            "choices"
        ][0]["message"]["content"]

    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ) as error:
        raise Exception(
            "AI se invalid response receive hua."
        ) from error

    if not generated_content:
        raise Exception(
            "AI ne empty response return kiya."
        )

    return generated_content.strip()


@login_required
def code_home(request):
    generated_output = None

    if request.method == "POST":
        form = AICodeGeneratorForm(request.POST)

        if form.is_valid():
            title = form.cleaned_data["title"]

            programming_language = form.cleaned_data[
                "programming_language"
            ]

            mode = form.cleaned_data["mode"]
            prompt = form.cleaned_data["prompt"]

            try:
                generated_output = generate_code_with_ai(
                    title=title,
                    programming_language=programming_language,
                    mode=mode,
                    user_prompt=prompt,
                )

                AICode.objects.create(
                    user=request.user,
                    title=title,
                    programming_language=programming_language,
                    mode=mode,
                    prompt=prompt,
                    generated_code=generated_output,
                )

                messages.success(
                    request,
                    "Code successfully generate ho gaya.",
                )

            except requests.Timeout:
                messages.error(
                    request,
                    "AI response mein zyada time lag gaya. "
                    "Dobara try karein.",
                )

            except requests.ConnectionError:
                messages.error(
                    request,
                    "Internet ya OpenRouter server se connection "
                    "nahi ban saka.",
                )

            except requests.RequestException as error:
                messages.error(
                    request,
                    f"Network error: {error}",
                )

            except Exception as error:
                messages.error(
                    request,
                    f"Code generate nahi ho saka: {error}",
                )

    else:
        form = AICodeGeneratorForm()

    recent_codes = AICode.objects.filter(
        user=request.user
    ).order_by("-created_at")[:10]

    context = {
        "form": form,
        "recent_codes": recent_codes,
        "generated_output": generated_output,
    }

    return render(
        request,
        "ai_code/code_home.html",
        context,
    )