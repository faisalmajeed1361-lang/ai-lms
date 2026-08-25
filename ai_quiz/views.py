import json
import re
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from .forms import QuizGeneratorForm
from .models import Quiz, QuizAttempt
from ai_tutor.utils import generate_ai_text

def clean_ai_json(ai_text):
    """
    AI response ke andar markdown code fences ya extra text remove karta hai
    aur valid Python dictionary return karta hai.
    """

    if not ai_text:
        raise ValueError("AI returned an empty response.")

    cleaned_text = ai_text.strip()

    # ```json aur ``` remove karna
    cleaned_text = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned_text,
        flags=re.IGNORECASE
    )

    cleaned_text = re.sub(
        r"\s*```$",
        "",
        cleaned_text
    )

    # JSON object ka starting aur ending portion nikalna
    first_brace = cleaned_text.find("{")
    last_brace = cleaned_text.rfind("}")

    if first_brace == -1 or last_brace == -1:
        raise ValueError("AI response does not contain valid JSON.")

    cleaned_text = cleaned_text[first_brace:last_brace + 1]

    try:
        quiz_data = json.loads(cleaned_text)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"AI returned invalid JSON: {error}"
        ) from error

    return quiz_data


def validate_quiz_data(quiz_data, expected_questions):
    """
    AI ke generated quiz JSON ko validate karta hai.
    """

    if not isinstance(quiz_data, dict):
        raise ValueError("Quiz data must be a JSON object.")

    questions = quiz_data.get("questions")

    if not isinstance(questions, list):
        raise ValueError(
            "Quiz response must contain a questions list."
        )

    if len(questions) == 0:
        raise ValueError("AI did not generate any questions.")

    validated_questions = []

    for index, question_data in enumerate(questions, start=1):

        if not isinstance(question_data, dict):
            raise ValueError(
                f"Question {index} has an invalid format."
            )

        question_text = str(
            question_data.get("question", "")
        ).strip()

        options = question_data.get("options", [])

        correct_answer = str(
            question_data.get("correct_answer", "")
        ).strip()

        explanation = str(
            question_data.get("explanation", "")
        ).strip()

        if not question_text:
            raise ValueError(
                f"Question {index} text is missing."
            )

        if not isinstance(options, list) or len(options) != 4:
            raise ValueError(
                f"Question {index} must contain exactly four options."
            )

        options = [
            str(option).strip()
            for option in options
        ]

        if any(not option for option in options):
            raise ValueError(
                f"Question {index} contains an empty option."
            )

        if correct_answer not in options:
            raise ValueError(
                f"Question {index} correct answer is not present "
                "inside its options."
            )

        validated_questions.append({
            "question": question_text,
            "options": options,
            "correct_answer": correct_answer,
            "explanation": explanation or (
                "No explanation was provided."
            ),
        })

    # AI kabhi requested count se zyada questions generate kare
    # to requested number tak limit kar denge.
    validated_questions = validated_questions[:expected_questions]

    return {
        "questions": validated_questions
    }


@login_required
def quiz_home(request):
    """
    Quiz generator form show karta hai aur AI se quiz generate karta hai.
    """

    if request.method == "POST":
        form = QuizGeneratorForm(request.POST)

        if form.is_valid():
            subject = form.cleaned_data["subject"].strip()
            topic = form.cleaned_data["topic"].strip()
            difficulty = form.cleaned_data["difficulty"]

            number_of_questions = int(
                form.cleaned_data["number_of_questions"]
            )

            prompt = f"""
Generate a professional multiple-choice quiz.

Subject: {subject}
Topic: {topic}
Difficulty: {difficulty}
Number of questions: {number_of_questions}

Return only valid JSON. Do not add markdown, headings, notes,
code fences or any text outside the JSON.

Use exactly this structure:

{{
  "questions": [
    {{
      "question": "Question text",
      "options": [
        "Option A",
        "Option B",
        "Option C",
        "Option D"
      ],
      "correct_answer": "One complete option exactly as written above",
      "explanation": "A clear and short explanation"
    }}
  ]
}}

Important rules:

1. Generate exactly {number_of_questions} questions.
2. Every question must have exactly four unique options.
3. The correct_answer must exactly match one option.
4. Questions must match the {difficulty} difficulty level.
5. Avoid duplicate questions.
6. Do not include answer labels such as A, B, C or D.
7. Return valid JSON only.
"""

            try:
                ai_response = generate_ai_text(
    prompt=prompt,
    system_prompt=(
        "You are a professional quiz generator. "
        "Return only valid JSON with no markdown or extra text."
    ),
    temperature=0.2,
    max_tokens=2500,
)

                quiz_data = clean_ai_json(ai_response)

                validated_quiz_data = validate_quiz_data(
                    quiz_data,
                    number_of_questions
                )

                quiz = Quiz.objects.create(
                    user=request.user,
                    subject=subject,
                    topic=topic,
                    difficulty=difficulty,
                    number_of_questions=len(
                        validated_quiz_data["questions"]
                    ),
                    ai_response=validated_quiz_data
                )

                messages.success(
                    request,
                    "Quiz successfully generated."
                )

                return redirect(
                    "ai_quiz:quiz_attempt",
                    quiz_id=quiz.id
                )

            except Exception as error:
                messages.error(
                    request,
                    f"Quiz generate nahi ho saka: {error}"
                )

    else:
        form = QuizGeneratorForm()

    recent_quizzes = Quiz.objects.filter(
        user=request.user
    ).order_by("-created_at")[:10]

    context = {
        "form": form,
        "recent_quizzes": recent_quizzes,
    }

    return render(
        request,
        "ai_quiz/quiz_home.html",
        context
    )


@login_required
def quiz_attempt(request, quiz_id):
    """
    Generated quiz attempt page show karta hai.
    """

    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        user=request.user
    )

    questions = quiz.ai_response.get("questions", [])

    if not questions:
        raise Http404("This quiz does not contain questions.")

    context = {
        "quiz": quiz,
        "questions": questions,
        "total_questions": len(questions),
    }

    return render(
        request,
        "ai_quiz/quiz_attempt.html",
        context
    )


@login_required
def submit_quiz(request, quiz_id):
    """
    Student ke selected answers check karta hai aur score calculate karta hai.
    """

    if request.method != "POST":
        return redirect(
            "ai_quiz:quiz_attempt",
            quiz_id=quiz_id
        )

    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        user=request.user
    )

    questions = quiz.ai_response.get("questions", [])

    if not questions:
        messages.error(
            request,
            "Quiz questions nahi mile."
        )

        return redirect(
            "ai_quiz:quiz_home"
        )

    score = 0
    review_data = []

    for index, question_data in enumerate(questions):

        field_name = f"question_{index}"

        selected_answer = request.POST.get(
            field_name,
            ""
        ).strip()

        correct_answer = str(
            question_data.get("correct_answer", "")
        ).strip()

        is_correct = (
            selected_answer == correct_answer
        )

        if is_correct:
            score += 1

        review_data.append({
            "number": index + 1,
            "question": question_data.get(
                "question",
                ""
            ),
            "options": question_data.get(
                "options",
                []
            ),
            "selected_answer": selected_answer,
            "correct_answer": correct_answer,
            "explanation": question_data.get(
                "explanation",
                ""
            ),
            "is_correct": is_correct,
        })

    total_questions = len(questions)

    percentage = (
        round((score / total_questions) * 100, 2)
        if total_questions > 0
        else 0
    )

    wrong_answers = total_questions - score

    if percentage >= 90:
        grade = "A+"
    elif percentage >= 80:
        grade = "A"
    elif percentage >= 70:
        grade = "B"
    elif percentage >= 60:
        grade = "C"
    elif percentage >= 50:
        grade = "D"
    else:
        grade = "F"

    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        student=request.user,
        score=score,
        total_questions=total_questions,
        percentage=percentage
    )

    context = {
        "quiz": quiz,
        "attempt": attempt,
        "score": score,
        "wrong_answers": wrong_answers,
        "total_questions": total_questions,
        "percentage": percentage,
        "grade": grade,
        "review_data": review_data,
    }

    return render(
        request,
        "ai_quiz/quiz_result.html",
        context
    )


@login_required
def delete_quiz(request, quiz_id):
    """
    Current user ka generated quiz delete karta hai.
    """

    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        user=request.user
    )

    if request.method == "POST":
        quiz.delete()

        messages.success(
            request,
            "Quiz successfully deleted."
        )

    return redirect("ai_quiz:quiz_home")