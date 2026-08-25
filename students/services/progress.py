from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from students.models import (
    LearningActivity,
    StudentProfile,
    StudentSubject,
)


DAILY_SUBJECT_PROGRESS_LIMIT = 10


@transaction.atomic
def record_learning_activity(
    *,
    user,
    student_subject_id,
    activity_type,
    title,
    duration_minutes=0,
    requested_progress=1,
    description="",
    metadata=None,
):
    """
    Record genuine learning work and safely update subject progress.

    Security:
    - the subject must belong to the logged-in user;
    - inactive subjects cannot receive progress.

    Anti-abuse:
    - a subject can gain at most 10% progress per local day;
    - total subject progress can never exceed 100%.
    """

    try:
        requested_progress = max(
            0,
            int(requested_progress or 0),
        )
        duration_minutes = max(
            0,
            int(duration_minutes or 0),
        )
    except (TypeError, ValueError):
        return {
            "activity": None,
            "progress_awarded": 0,
            "progress_percentage": None,
        }

    profile = (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )

    if profile is None:
        return {
            "activity": None,
            "progress_awarded": 0,
            "progress_percentage": None,
        }

    # General learning activity (for example a quiz whose course
    # is not present in My Learning Subjects). It is recorded for
    # statistics and streaks but does not change subject progress.
    if not student_subject_id:
        activity = LearningActivity.objects.create(
            student=profile,
            student_subject=None,
            activity_type=activity_type,
            title=str(
                title or "Learning activity"
            )[:255],
            description=str(description or ""),
            duration_minutes=duration_minutes,
            progress_delta=0,
            metadata=metadata or {},
        )

        return {
            "activity": activity,
            "progress_awarded": 0,
            "progress_percentage": None,
            "subject_name": None,
        }

    try:
        student_subject_id = int(
            student_subject_id
        )
    except (TypeError, ValueError):
        return {
            "activity": None,
            "progress_awarded": 0,
            "progress_percentage": None,
        }

    student_subject = (
        StudentSubject.objects
        .select_for_update()
        .select_related("subject")
        .filter(
            id=student_subject_id,
            student=profile,
            is_active=True,
        )
        .first()
    )

    if student_subject is None:
        return {
            "activity": None,
            "progress_awarded": 0,
            "progress_percentage": None,
        }

    today_progress = (
        LearningActivity.objects
        .filter(
            student=profile,
            student_subject=student_subject,
            created_at__date=timezone.localdate(),
        )
        .aggregate(total=Sum("progress_delta"))
        .get("total")
        or 0
    )

    daily_remaining = max(
        0,
        DAILY_SUBJECT_PROGRESS_LIMIT - today_progress,
    )

    subject_remaining = max(
        0,
        100 - student_subject.progress_percentage,
    )

    progress_awarded = min(
        requested_progress,
        daily_remaining,
        subject_remaining,
    )

    activity = LearningActivity.objects.create(
        student=profile,
        student_subject=student_subject,
        activity_type=activity_type,
        title=str(title or "Learning activity")[:255],
        description=str(description or ""),
        duration_minutes=duration_minutes,
        progress_delta=progress_awarded,
        metadata=metadata or {},
    )

    if progress_awarded:
        student_subject.progress_percentage += (
            progress_awarded
        )
        student_subject.save(
            update_fields=(
                "progress_percentage",
                "updated_at",
            )
        )

    return {
        "activity": activity,
        "progress_awarded": progress_awarded,
        "progress_percentage": (
            student_subject.progress_percentage
        ),
        "subject_name": student_subject.subject.name,
    }