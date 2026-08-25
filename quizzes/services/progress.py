import re

from django.utils import timezone

from students.models import (
    StudentProfile,
    StudentSubject,
)
from students.services.progress import (
    record_learning_activity,
)


def _normalise(value):
    return " ".join(
        re.sub(
            r"[^a-z0-9]+",
            " ",
            str(value or "").lower(),
        ).split()
    )


def _find_matching_student_subject(user, course):
    """
    Quiz course ko student ke selected learning subject
    ke saath match karta hai.
    """

    profile = (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )

    if profile is None:
        return None

    course_title = _normalise(course.title)
    course_code = _normalise(course.code)

    student_subjects = (
        StudentSubject.objects
        .filter(
            student=profile,
            is_active=True,
        )
        .select_related("subject")
        .order_by(
            "priority",
            "-updated_at",
        )
    )

    # Exact subject title ya course code match.
    for student_subject in student_subjects:
        subject_name = _normalise(
            student_subject.subject.name
        )

        if subject_name in {
            course_title,
            course_code,
        }:
            return student_subject

    # Partial meaningful match:
    # Python <-> Python Programming
    for student_subject in student_subjects:
        subject_name = _normalise(
            student_subject.subject.name
        )

        if len(subject_name) < 3:
            continue

        if (
            subject_name in course_title
            or course_title in subject_name
        ):
            return student_subject

    return None


def _progress_for_percentage(percentage):
    if percentage >= 90:
        return 5

    if percentage >= 80:
        return 4

    if percentage >= 60:
        return 3

    if percentage >= 40:
        return 2

    return 1


def record_quiz_learning_activity(
    *,
    user,
    attempt,
):
    """
    Submitted quiz ko student learning activity mein
    record karta hai.

    Agar koi answer manual grading ke liye pending ho,
    to final learning progress award nahi hoti.
    """

    quiz = attempt.quiz

    total_marks = int(
        attempt.total_marks or 0
    )

    score = int(
        attempt.score or 0
    )

    percentage = (
        round(
            (score / total_marks) * 100,
            2,
        )
        if total_marks > 0
        else 0
    )

    # grading_status model field par depend nahi karna.
    has_pending_answers = (
        attempt.answers
        .filter(is_graded=False)
        .exists()
    )

    grading_status = (
        "pending_review"
        if has_pending_answers
        else "graded"
    )

    requested_progress = (
        0
        if has_pending_answers
        else _progress_for_percentage(
            percentage
        )
    )

    student_subject = (
        _find_matching_student_subject(
            user,
            quiz.course,
        )
    )

    # Automatically graded question types.
    objective_question_types = (
        "mcq",
        "true_false",
    )

    incorrect_answers = list(
        attempt.answers
        .filter(
            question__question_type__in=(
                objective_question_types
            ),
            is_correct=False,
        )
        .values_list(
            "question_id",
            flat=True,
        )
    )

    answered_count = (
        attempt.answers.count()
    )

    correct_count = (
        attempt.answers
        .filter(
            question__question_type__in=(
                objective_question_types
            ),
            is_correct=True,
        )
        .count()
    )

    # submitted_at missing ho to current time use hogi.
    submitted_at = (
        attempt.submitted_at
        or timezone.now()
    )

    started_at = (
        attempt.started_at
        or submitted_at
    )

    elapsed_seconds = max(
        0,
        int(
            (
                submitted_at
                - started_at
            ).total_seconds()
        ),
    )

    calculated_minutes = round(
        elapsed_seconds / 60
    )

    duration_minutes = max(
        1,
        min(
            int(quiz.duration_minutes or 1),
            max(1, calculated_minutes),
        ),
    )

    return record_learning_activity(
        user=user,

        student_subject_id=(
            student_subject.id
            if student_subject
            else None
        ),

        activity_type="quiz",

        title=f"Quiz: {quiz.title}",

        description=(
            f"Scored {score}/{total_marks} "
            f"({percentage}%)."
        ),

        duration_minutes=duration_minutes,

        requested_progress=(
            requested_progress
        ),

        metadata={
            "quiz_id": quiz.id,
            "attempt_id": attempt.id,
            "course_id": quiz.course_id,
            "course_title": (
                quiz.course.title
            ),
            "score": score,
            "total_marks": total_marks,
            "percentage": percentage,
            "answered_count": (
                answered_count
            ),
            "correct_count": (
                correct_count
            ),
            "incorrect_question_ids": (
                incorrect_answers
            ),
            "grading_status": (
                grading_status
            ),
        },
    )