from django.db.models import Sum
from accounts.decorators import student_required
from students.models import (
    LearningActivity,
    StudentProfile,
    StudentSubject,
)
import json
from datetime import date
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .services.learning_intelligence import (
    build_learning_dna,
    build_misconceptions,
    build_skill_passport,
)
from accounts.decorators import (
    admin_required,
    student_required,
    teacher_required,
)
from ai_companion.models import Conversation
from assignments.models import AssignmentSubmission
from courses.models import Course, Enrollment
from dashboard.models import StudyPlanTask
from dashboard.services.study_plan import generate_daily_study_plan
from fees.models import FeePayment, FeeVoucher
from quizzes.models import Quiz
from students.models import (
    LearningSubject,
    StudentProfile,
    StudentSubject,
)
from students.services.progress import record_learning_activity
from teachers.models import TeacherProfile

from .services.recommendations import build_ai_recommendations
from .services.statistics import build_student_statistics
from .services.weak_concepts import (
    build_weak_concept_recommendation,
    build_weak_concepts,
)


@student_required
def student_dashboard(request):
    """
    Main ALI-powered student dashboard.

    Dashboard par:
    - real statistics;
    - recent ALI chats;
    - selected subjects;
    - AI recommendations;
    - weak concepts;
    - today's real ALI study plan
    show hota hai.
    """

    recent_ai_chats = (
        Conversation.objects
        .filter(
            student=request.user,
            is_archived=False,
        )
        .order_by("-last_message_at")[:3]
    )

    student_profile = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    student_subjects = (
        StudentSubject.objects
        .filter(
            student=student_profile,
            is_active=True,
        )
        .select_related("subject")
        .order_by(
            "priority",
            "-updated_at",
        )[:8]
        if student_profile
        else StudentSubject.objects.none()
    )

    ai_recommendations = (
        build_ai_recommendations(
            request.user,
            limit=3,
        )
    )

    student_statistics = (
        build_student_statistics(
            request.user
        )
    )

    weak_concepts = build_weak_concepts(
        request.user,
        limit=4,
    )

    weak_concept_recommendation = (
        build_weak_concept_recommendation(
            weak_concepts
        )
    )

    # Generate or load today's real ALI study plan.
    today_study_plan = generate_daily_study_plan(
        request.user
    )

    today_study_tasks = (
        today_study_plan.tasks
        .select_related(
            "student_subject",
            "student_subject__subject",
        )
        .all()[:5]
    )

    context = {
        "active_page": "dashboard",

        "student_name": (
            request.user.first_name
            or request.user.username
        ),

        **student_statistics,

        "recent_ai_chats": recent_ai_chats,
        "student_subjects": student_subjects,
        "ai_recommendations": ai_recommendations,

        "weak_concepts": weak_concepts,

        "weak_concept_recommendation": (
            weak_concept_recommendation
        ),

        # Real daily study plan data.
        "today_study_plan": today_study_plan,
        "today_study_tasks": today_study_tasks,

        "today_plan_total_tasks": (
            today_study_plan.total_tasks
        ),

        "today_plan_completed_tasks": (
            today_study_plan.completed_tasks
        ),

        "today_plan_completion": (
            today_study_plan.completion_percentage
        ),
    }

    return render(
        request,
        "dashboard/student_dashboard.html",
        context,
    )


@student_required
@require_POST
def add_learning_subject(request):
    try:
        data = json.loads(
            request.body.decode("utf-8")
        )
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid request data.",
            },
            status=400,
        )

    subject_name = " ".join(
        str(data.get("subject_name", "")).split()
    ).strip()

    current_level = str(
        data.get("current_level", "new")
    ).strip()

    learning_goal = str(
        data.get("learning_goal", "")
    ).strip()

    target_date_value = str(
        data.get("target_date", "")
    ).strip()

    if not subject_name:
        return JsonResponse(
            {
                "success": False,
                "error": "Subject name is required.",
            },
            status=400,
        )

    if len(subject_name) > 200:
        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Subject name is too long."
                ),
            },
            status=400,
        )

    allowed_levels = {
        "new",
        "beginner",
        "intermediate",
        "advanced",
    }

    if current_level not in allowed_levels:
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid learning level.",
            },
            status=400,
        )

    try:
        weekly_study_minutes = int(
            data.get("weekly_study_minutes", 300)
        )
        priority = int(
            data.get("priority", 3)
        )
    except (TypeError, ValueError):
        return JsonResponse(
            {
                "success": False,
                "error": "Study time or priority is invalid.",
            },
            status=400,
        )

    if not 30 <= weekly_study_minutes <= 10080:
        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Weekly study time must be between "
                    "30 and 10080 minutes."
                ),
            },
            status=400,
        )

    if not 1 <= priority <= 5:
        return JsonResponse(
            {
                "success": False,
                "error": "Priority must be from 1 to 5.",
            },
            status=400,
        )

    parsed_target_date = None

    if target_date_value:
        try:
            parsed_target_date = date.fromisoformat(
                target_date_value
            )
        except ValueError:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Target date is invalid.",
                },
                status=400,
            )

        if parsed_target_date < date.today():
            return JsonResponse(
                {
                    "success": False,
                    "error": (
                        "Target date cannot be in the past."
                    ),
                },
                status=400,
            )

    student_profile, _ = (
        StudentProfile.objects.get_or_create(
            user=request.user
        )
    )

    subject = (
        LearningSubject.objects
        .filter(name__iexact=subject_name)
        .first()
    )

    if subject is None:
        subject = LearningSubject.objects.create(
            name=subject_name,
            created_by=request.user,
        )

    student_subject, created = (
        StudentSubject.objects.update_or_create(
            student=student_profile,
            subject=subject,
            defaults={
                "current_level": current_level,
                "learning_goal": learning_goal,
                "weekly_study_minutes": (
                    weekly_study_minutes
                ),
                "target_date": parsed_target_date,
                "priority": priority,
                "is_active": True,
            },
        )
    )

    return JsonResponse(
        {
            "success": True,
            "created": created,
            "subject": {
                "id": student_subject.id,
                "name": subject.name,
                "level": (
                    student_subject
                    .get_current_level_display()
                ),
                "goal": student_subject.learning_goal,
                "weekly_study_minutes": (
                    student_subject
                    .weekly_study_minutes
                ),
                "priority": student_subject.priority,
                "progress_percentage": (
                    student_subject
                    .progress_percentage
                ),
            },
        }
    )


@teacher_required
def teacher_dashboard(request):
    context = {
        "teacher_name": (
            request.user.first_name
            or request.user.username
        ),
    }

    return render(
        request,
        "dashboard/teacher_dashboard.html",
        context,
    )


@admin_required
def admin_dashboard(request):
    """Central institution administration dashboard."""

    User = get_user_model()

    total_collected = (
        FeeVoucher.objects
        .filter(status="Paid")
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or 0
    )

    context = {
        "active_page": "admin_dashboard",
        "admin_name": (
            request.user.first_name
            or request.user.username
        ),
        "total_students": StudentProfile.objects.count(),
        "total_teachers": TeacherProfile.objects.count(),
        "total_admins": User.objects.filter(
            role="admin",
        ).count(),
        "total_courses": Course.objects.count(),
        "total_enrollments": Enrollment.objects.count(),
        "published_quizzes": Quiz.objects.filter(
            status="published",
        ).count(),
        "pending_submissions": (
            AssignmentSubmission.objects
            .filter(checked=False)
            .count()
        ),
        "total_vouchers": FeeVoucher.objects.count(),
        "paid_vouchers": FeeVoucher.objects.filter(
            status="Paid",
        ).count(),
        "pending_vouchers": FeeVoucher.objects.filter(
            status__in=("Pending", "Overdue"),
        ).count(),
        "pending_payments": FeePayment.objects.filter(
            status="Pending",
        ).count(),
        "verified_payments": FeePayment.objects.filter(
            status="Verified",
        ).count(),
        "total_collected": total_collected,
        "recent_vouchers": (
            FeeVoucher.objects
            .select_related("student", "student__user")
            .order_by("-created_at")[:5]
        ),
        "recent_payments": (
            FeePayment.objects
            .select_related(
                "voucher",
                "voucher__student",
                "voucher__student__user",
            )
            .order_by("-paid_at")[:5]
        ),
    }

    return render(
        request,
        "dashboard/admin_dashboard.html",
        context,
    )


@student_required
def study_planner(request):
    """
    Display or generate today's ALI study plan.
    """

    plan = generate_daily_study_plan(
        request.user
    )

    tasks = (
        plan.tasks
        .select_related(
            "student_subject",
            "student_subject__subject",
        )
        .all()
    )

    context = {
        "active_page": "study_planner",
        "plan": plan,
        "study_tasks": tasks,
        "completed_tasks": plan.completed_tasks,
        "total_tasks": plan.total_tasks,
        "completion_percentage": (
            plan.completion_percentage
        ),
    }

    return render(
        request,
        "dashboard/study_planner.html",
        context,
    )


@student_required
@require_POST
@transaction.atomic
def start_study_plan_task(request, task_id):
    """
    Mark a task as started, then open its relevant page.
    """

    task = get_object_or_404(
        StudyPlanTask.objects
        .select_for_update()
        .select_related(
            "plan",
            "plan__student",
        ),
        id=task_id,
        plan__student__user=request.user,
    )

    if task.status == "pending":
        task.mark_started()

    destination = str(
        task.action_url or ""
    ).strip()

    # Only internal project URLs are allowed.
    if (
        destination.startswith("/")
        and not destination.startswith("//")
    ):
        return redirect(destination)

    messages.success(
        request,
        f'"{task.title}" is now in progress.'
    )

    return redirect(
        "dashboard:study_planner"
    )


@student_required
@require_POST
@transaction.atomic
def complete_study_plan_task(
    request,
    task_id,
):
    """
    Complete a task and record genuine learning activity.
    Repeated clicks cannot award progress again.
    """

    task = get_object_or_404(
        StudyPlanTask.objects
        .select_for_update()
        .select_related(
            "plan",
            "plan__student",
            "student_subject",
            "student_subject__subject",
        ),
        id=task_id,
        plan__student__user=request.user,
    )

    if task.status == "completed":
        messages.info(
            request,
            "This task is already completed."
        )

        return redirect(
            "dashboard:study_planner"
        )

    if task.status == "skipped":
        messages.error(
            request,
            "A skipped task cannot be completed.",
        )

        return redirect(
            "dashboard:study_planner"
        )

    task.mark_completed()

    activity_result = record_learning_activity(
        user=request.user,
        student_subject_id=(
            task.student_subject_id
        ),
        activity_type="study_session",
        title=task.title,
        description=task.description,
        duration_minutes=(
            task.duration_minutes
        ),
        requested_progress=(
            task.progress_reward
        ),
        metadata={
            "study_plan_id": task.plan_id,
            "study_plan_task_id": task.id,
            "task_type": task.task_type,
            "plan_date": str(
                task.plan.plan_date
            ),
            "source": "ali_study_plan",
        },
    )

    progress_awarded = (
        activity_result.get(
            "progress_awarded",
            0,
        )
    )

    if progress_awarded:
        success_message = (
            f'"{task.title}" completed. '
            f'Your subject progress increased by '
            f'{progress_awarded}%.'
        )
    else:
        success_message = (
            f'"{task.title}" completed successfully.'
        )

    messages.success(
        request,
        success_message,
    )

    return redirect(
        "dashboard:study_planner"
    )


@student_required
@require_POST
@transaction.atomic
def skip_study_plan_task(request, task_id):
    """
    Skip a task without awarding learning progress.
    """

    task = get_object_or_404(
        StudyPlanTask.objects
        .select_for_update()
        .select_related(
            "plan",
            "plan__student",
        ),
        id=task_id,
        plan__student__user=request.user,
    )

    if task.status == "completed":
        messages.error(
            request,
            "A completed task cannot be skipped."
        )

        return redirect(
            "dashboard:study_planner"
        )

    task.status = "skipped"

    task.save(
        update_fields=(
            "status",
            "updated_at",
        )
    )

    messages.info(
        request,
        f'"{task.title}" was skipped.'
    )

    return redirect(
        "dashboard:study_planner"
    )


@student_required
@require_POST
def regenerate_study_plan(request):
    """
    Delete today's tasks and generate an updated ALI plan.
    """

    generate_daily_study_plan(
        request.user,
        force_regenerate=True,
    )

    messages.success(
        request,
        "ALI generated a new study plan for today."
    )

    return redirect(
        "dashboard:study_planner"
    )

@student_required
def learning_dna(request):
    context = {
        "active_page": "learning_dna",
        **build_learning_dna(request.user),
    }

    return render(
        request,
        "dashboard/learning_dna.html",
        context,
    )


@student_required
def misconceptions(request):
    context = {
        "active_page": "misconceptions",
        "misconceptions": build_misconceptions(
            request.user
        ),
    }

    return render(
        request,
        "dashboard/misconceptions.html",
        context,
    )


@student_required
def skill_passport(request):
    context = {
        "active_page": "skill_passport",
        **build_skill_passport(request.user),
    }

    return render(
        request,
        "dashboard/skill_passport.html",
        context,
    )


@student_required
def student_settings(request):
    profile, _ = StudentProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":
        first_name = request.POST.get(
            "first_name",
            "",
        ).strip()

        last_name = request.POST.get(
            "last_name",
            "",
        ).strip()

        phone = request.POST.get(
            "phone",
            "",
        ).strip()

        learning_type = request.POST.get(
            "learning_type",
            "self_study",
        )

        preferred_language = request.POST.get(
            "preferred_language",
            "english",
        )

        custom_language = request.POST.get(
            "custom_language",
            "",
        ).strip()

        learning_goal = request.POST.get(
            "learning_goal",
            "",
        ).strip()

        institution_name = request.POST.get(
            "institution_name",
            "",
        ).strip()

        level_name = request.POST.get(
            "level_name",
            "",
        ).strip()

        department = request.POST.get(
            "department",
            "",
        ).strip()

        try:
            daily_study_minutes = int(
                request.POST.get(
                    "daily_study_minutes",
                    60,
                )
            )
        except (TypeError, ValueError):
            daily_study_minutes = 60

        daily_study_minutes = min(
            1440,
            max(15, daily_study_minutes),
        )

        allowed_learning_types = {
            value
            for value, _label
            in profile._meta.get_field(
                "learning_type"
            ).choices
        }

        allowed_languages = {
            value
            for value, _label
            in profile._meta.get_field(
                "preferred_language"
            ).choices
        }

        if learning_type not in allowed_learning_types:
            learning_type = "self_study"

        if preferred_language not in allowed_languages:
            preferred_language = "english"

        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.phone = phone

        request.user.save(
            update_fields=(
                "first_name",
                "last_name",
                "phone",
            )
        )

        profile.learning_type = learning_type
        profile.preferred_language = preferred_language
        profile.custom_language = custom_language
        profile.learning_goal = learning_goal
        profile.institution_name = institution_name
        profile.level_name = level_name
        profile.department = department
        profile.daily_study_minutes = daily_study_minutes
        profile.save()

        messages.success(
            request,
            "Your learning settings were updated.",
        )

        return redirect(
            "dashboard:student_settings"
        )

    context = {
        "active_page": "settings",
        "profile": profile,
    }

    return render(
        request,
        "dashboard/student_settings.html",
        context,
    )
@student_required
def learning_analytics(request):
    profile = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    activities = (
        LearningActivity.objects
        .filter(student=profile)
        .select_related(
            "student_subject",
            "student_subject__subject",
        )
        .order_by("-created_at")
        if profile
        else LearningActivity.objects.none()
    )

    subjects = (
        StudentSubject.objects
        .filter(
            student=profile,
            is_active=True,
        )
        .select_related("subject")
        .order_by(
            "-progress_percentage",
            "priority",
        )
        if profile
        else StudentSubject.objects.none()
    )

    total_minutes = (
        activities.aggregate(
            total=Sum("duration_minutes")
        )["total"]
        or 0
    )

    total_progress = sum(
        subject.progress_percentage
        for subject in subjects
    )

    subject_count = subjects.count()

    average_progress = (
        round(total_progress / subject_count)
        if subject_count
        else 0
    )

    context = {
        "active_page": "learning_analytics",
        "profile": profile,
        "subjects": subjects,
        "recent_activities": activities[:10],
        "total_activities": activities.count(),
        "total_minutes": total_minutes,
        "average_progress": average_progress,
        "subject_count": subject_count,
    }

    return render(
        request,
        "dashboard/learning_analytics.html",
        context,
    )