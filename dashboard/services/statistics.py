from datetime import timedelta

from django.db.models import Avg, Sum
from django.utils import timezone

from ai_companion.models import Message
from quizzes.models import QuizAttempt
from results.models import Result
from students.models import (
    LearningActivity,
    StudentProfile,
    StudentSubject,
)


def _safe_percentage(score, total):
    if not total:
        return None

    return max(
        0,
        min(
            100,
            (float(score) / float(total)) * 100,
        ),
    )


def _average(values):
    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return 0

    return round(sum(values) / len(values))


def _format_minutes(total_minutes):
    total_minutes = max(
        0,
        int(total_minutes or 0),
    )

    hours, minutes = divmod(
        total_minutes,
        60,
    )

    if hours and minutes:
        return f"{hours}h {minutes}m"

    if hours:
        return f"{hours}h"

    return f"{minutes}m"


def _local_date(value):
    if value is None:
        return None

    if timezone.is_aware(value):
        return timezone.localtime(value).date()

    return value.date()


def _calculate_learning_streak(user, profile):
    """
    Calculate consecutive active learning days from:
    - ALI messages;
    - submitted quizzes;
    - subject-plan updates.

    A streak may continue from yesterday when the student
    has not studied yet today.
    """

    activity_dates = set()

    message_dates = (
        Message.objects
        .filter(conversation__student=user)
        .order_by("-created_at")
        .values_list("created_at", flat=True)[:365]
    )

    for value in message_dates:
        activity_date = _local_date(value)

        if activity_date:
            activity_dates.add(activity_date)

    attempt_dates = (
        QuizAttempt.objects
        .filter(
            student=user,
            is_submitted=True,
        )
        .order_by("-submitted_at", "-started_at")
        .values_list(
            "submitted_at",
            "started_at",
        )[:180]
    )

    for submitted_at, started_at in attempt_dates:
        activity_date = _local_date(
            submitted_at or started_at
        )

        if activity_date:
            activity_dates.add(activity_date)

    if profile:
        learning_activity_dates = (
            LearningActivity.objects
            .filter(student=profile)
            .order_by("-created_at")
            .values_list(
                "created_at",
                flat=True,
            )[:365]
        )

        for value in learning_activity_dates:
            activity_date = _local_date(value)

            if activity_date:
                activity_dates.add(activity_date)

        subject_dates = (
            StudentSubject.objects
            .filter(student=profile)
            .order_by("-updated_at")
            .values_list("updated_at", flat=True)[:100]
        )

        for value in subject_dates:
            activity_date = _local_date(value)

            if activity_date:
                activity_dates.add(activity_date)

    if not activity_dates:
        return 0

    today = timezone.localdate()

    if today in activity_dates:
        current_date = today
    elif (
        today - timedelta(days=1)
        in activity_dates
    ):
        current_date = (
            today - timedelta(days=1)
        )
    else:
        return 0

    streak = 0

    while current_date in activity_dates:
        streak += 1
        current_date -= timedelta(days=1)

    return streak


def build_student_statistics(user):
    """
    Return real values for Student Dashboard statistic cards.
    """

    profile = (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )

    submitted_attempts = (
        QuizAttempt.objects
        .filter(
            student=user,
            is_submitted=True,
        )
    )

    quiz_values = submitted_attempts.values_list(
        "score",
        "total_marks",
    )

    quiz_percentages = [
        _safe_percentage(score, total)
        for score, total in quiz_values
    ]

    quiz_average = _average(quiz_percentages)
    quizzes_taken = submitted_attempts.count()

    result_percentages = []

    if profile:
        published_results = (
            Result.objects
            .filter(
                student=profile,
                published=True,
            )
            .only(
                "obtained_marks",
                "total_marks",
            )
        )

        result_percentages = [
            _safe_percentage(
                result.obtained_marks,
                result.total_marks,
            )
            for result in published_results
        ]

    result_average = _average(
        result_percentages
    )

    subject_progress = 0
    active_subject_count = 0

    if profile:
        subject_summary = (
            StudentSubject.objects
            .filter(
                student=profile,
                is_active=True,
            )
            .aggregate(
                average=Avg(
                    "progress_percentage"
                )
            )
        )

        subject_progress = round(
            subject_summary["average"] or 0
        )

        active_subject_count = (
            StudentSubject.objects
            .filter(
                student=profile,
                is_active=True,
            )
            .count()
        )

    # Prefer structured subject progress. When the student
    # has no selected subject yet, use known performance.
    if active_subject_count:
        overall_progress = subject_progress
    else:
        performance_values = []

        if quiz_percentages:
            performance_values.append(
                quiz_average
            )

        if result_percentages:
            performance_values.append(
                result_average
            )

        overall_progress = _average(
            performance_values
        )

    # Combined learning score.
    skill_values = []

    if quiz_percentages:
        skill_values.append(quiz_average)

    if result_percentages:
        skill_values.append(result_average)

    if active_subject_count:
        skill_values.append(subject_progress)

    skill_score = _average(skill_values)

    # Prefer time recorded by real learning activities today.
    daily_study_minutes = 0

    if profile:
        daily_study_minutes = (
            LearningActivity.objects
            .filter(
                student=profile,
                created_at__date=timezone.localdate(),
            )
            .aggregate(
                total=Sum("duration_minutes")
            )
            .get("total")
            or 0
        )

    # Until timed activities exist, show the student's plan.
    if (
        not daily_study_minutes
        and profile
    ):
        daily_study_minutes = (
            profile.daily_study_minutes
        )

        if not daily_study_minutes:
            weekly_total = sum(
                StudentSubject.objects
                .filter(
                    student=profile,
                    is_active=True,
                )
                .values_list(
                    "weekly_study_minutes",
                    flat=True,
                )
            )

            daily_study_minutes = round(
                weekly_total / 7
            )

    learning_streak = (
        _calculate_learning_streak(
            user,
            profile,
        )
    )

    return {
        "overall_progress": overall_progress,
        "study_time": _format_minutes(
            daily_study_minutes
        ),
        "quizzes_taken": quizzes_taken,
        "ai_accuracy": quiz_average,
        "skill_score": skill_score,
        "learning_streak": learning_streak,
        "published_result_average": result_average,
        "active_subject_count": active_subject_count,
        "cgpa": (
            profile.cgpa
            if profile and profile.cgpa is not None
            else 0
        ),
    }