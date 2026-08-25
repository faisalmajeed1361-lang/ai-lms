from datetime import (
    datetime,
    time,
    timedelta,
)

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from dashboard.models import (
    DailyStudyPlan,
    StudyPlanTask,
)
from quizzes.models import StudentAnswer
from students.models import (
    StudentProfile,
    StudentSubject,
)


def _clean_text(value):
    return " ".join(
        str(value or "").split()
    ).strip()


def _scheduled_time(plan_date, minutes_from_start):
    """
    Study schedule ko 9:00 AM se start karta hai.
    """

    start_datetime = datetime.combine(
        plan_date,
        time(hour=9, minute=0),
    )

    scheduled_datetime = (
        start_datetime
        + timedelta(minutes=minutes_from_start)
    )

    return scheduled_datetime.time()


def _get_weak_concepts(user, limit=3):
    """
    Recent incorrectly answered quiz questions se weak
    concepts return karta hai.

    Sirf woh questions use honge jin ke saath teacher ne
    LearningConcept map kiya ho.
    """

    answers = (
        StudentAnswer.objects
        .filter(
            attempt__student=user,
            attempt__is_submitted=True,
            question__concept__isnull=False,
            is_graded=True,
            is_correct=False,
        )
        .select_related(
            "question__concept",
            "question__concept__topic",
            "question__quiz__course",
        )
        .order_by("-updated_at")
    )

    weak_concepts = []
    used_concept_ids = set()

    for answer in answers:
        concept = answer.question.concept

        if (
            concept is None
            or concept.id in used_concept_ids
        ):
            continue

        used_concept_ids.add(concept.id)

        weak_concepts.append({
            "concept": concept,
            "course": answer.question.quiz.course,
            "question": answer.question,
        })

        if len(weak_concepts) >= limit:
            break

    return weak_concepts


def _find_subject_for_course(
    student_subjects,
    course,
):
    """
    Course title/code ko student ke selected learning subject
    ke saath match karta hai.
    """

    course_title = _clean_text(
        course.title
    ).lower()

    course_code = _clean_text(
        course.code
    ).lower()

    for student_subject in student_subjects:
        subject_name = _clean_text(
            student_subject.subject.name
        ).lower()

        if subject_name in {
            course_title,
            course_code,
        }:
            return student_subject

        if (
            len(subject_name) >= 3
            and (
                subject_name in course_title
                or course_title in subject_name
            )
        ):
            return student_subject

    return None


def _add_task(
    task_list,
    *,
    plan,
    position,
    scheduled_minutes,
    title,
    description,
    task_type,
    duration_minutes,
    priority,
    ali_prompt="",
    action_url="",
    student_subject=None,
    progress_reward=1,
):
    """
    StudyPlanTask object prepare karta hai.
    Database bulk_create baad mein hogi.
    """

    task_list.append(
        StudyPlanTask(
            plan=plan,
            student_subject=student_subject,
            title=_clean_text(title)[:255],
            description=_clean_text(description),
            task_type=task_type,
            scheduled_time=_scheduled_time(
                plan.plan_date,
                scheduled_minutes,
            ),
            duration_minutes=max(
                1,
                int(duration_minutes),
            ),
            status="pending",
            priority=max(
                1,
                min(5, int(priority)),
            ),
            position=position,
            ali_prompt=_clean_text(ali_prompt),
            action_url=_clean_text(action_url)[:500],
            progress_reward=max(
                0,
                min(10, int(progress_reward)),
            ),
        )
    )


@transaction.atomic
def generate_daily_study_plan(
    user,
    *,
    force_regenerate=False,
):
    """
    Student ke liye current date ka ALI study plan generate karta hai.

    Data sources:
    - student profile;
    - selected learning subjects;
    - subject priorities;
    - subject progress;
    - recent incorrect quiz concepts;
    - available daily study time.

    Same date par duplicate plan create nahi hota.
    """

    profile, _ = (
        StudentProfile.objects
        .get_or_create(user=user)
    )

    today = timezone.localdate()

    plan, created = (
        DailyStudyPlan.objects
        .select_for_update()
        .get_or_create(
            student=profile,
            plan_date=today,
            defaults={
                "title": "Today's Smart Study Plan",
                "summary": (
                    "ALI generated this plan from your "
                    "subjects and learning performance."
                ),
                "source": "ali",
                "is_active": True,
            },
        )
    )

    if force_regenerate:
        plan.tasks.all().delete()

    elif plan.tasks.exists():
        return plan

    student_subjects = list(
        StudentSubject.objects
        .filter(
            student=profile,
            is_active=True,
        )
        .select_related("subject")
        .order_by(
            "priority",
            "progress_percentage",
            "-updated_at",
        )[:5]
    )

    weak_concepts = _get_weak_concepts(
        user,
        limit=3,
    )

    daily_minutes = max(
        30,
        min(
            480,
            int(
                profile.daily_study_minutes
                or 60
            ),
        ),
    )

    tasks = []
    position = 1
    scheduled_minutes = 0
    remaining_minutes = daily_minutes

    ali_chat_url = reverse(
        "ai_companion:chat"
    )

    quiz_list_url = reverse(
        "student_quiz_list"
    )

    # ========================================================
    # 1. Weak concepts receive highest priority
    # ========================================================

    for weak_item in weak_concepts:
        if remaining_minutes < 10:
            break

        concept = weak_item["concept"]
        course = weak_item["course"]

        duration = min(
            20,
            remaining_minutes,
        )

        student_subject = (
            _find_subject_for_course(
                student_subjects,
                course,
            )
        )

        _add_task(
            tasks,
            plan=plan,
            position=position,
            scheduled_minutes=scheduled_minutes,
            title=f"Review {concept.name}",
            description=(
                "Revise this weak concept with ALI "
                "before attempting more questions."
            ),
            task_type="concept_review",
            duration_minutes=duration,
            priority=1,
            ali_prompt=(
                f"Teach me the concept '{concept.name}' "
                f"from {course.title}. Explain my likely "
                "misconceptions, give a simple example, "
                "and then test my understanding."
            ),
            action_url=(
                f"{ali_chat_url}"
                f"?action=explain-topic"
                f"&concept={concept.id}"
            ),
            student_subject=student_subject,
            progress_reward=2,
        )

        position += 1
        scheduled_minutes += duration
        remaining_minutes -= duration

    # ========================================================
    # 2. Tasks from student-selected learning subjects
    # ========================================================

    for student_subject in student_subjects:
        if remaining_minutes < 10:
            break

        subject_name = (
            student_subject.subject.name
        )

        if student_subject.progress_percentage < 30:
            task_type = "concept_review"
            task_title = (
                f"Learn {subject_name} Fundamentals"
            )
            task_description = (
                "Build a clear foundation before moving "
                "to difficult practice."
            )
            prompt_action = "explain-topic"

        elif student_subject.progress_percentage < 70:
            task_type = "hands_on"
            task_title = (
                f"Practice {subject_name}"
            )
            task_description = (
                "Complete focused practice based on "
                "your current learning level."
            )
            prompt_action = "practice"

        else:
            task_type = "revision"
            task_title = (
                f"Revise {subject_name}"
            )
            task_description = (
                "Strengthen recall and check whether "
                "the subject is fully understood."
            )
            prompt_action = "revision"

        duration = min(
            25,
            remaining_minutes,
        )

        _add_task(
            tasks,
            plan=plan,
            position=position,
            scheduled_minutes=scheduled_minutes,
            title=task_title,
            description=task_description,
            task_type=task_type,
            duration_minutes=duration,
            priority=student_subject.priority,
            ali_prompt=(
                f"Help me study {subject_name}. "
                f"My current level is "
                f"{student_subject.get_current_level_display()}, "
                f"my progress is "
                f"{student_subject.progress_percentage}%, "
                f"and my goal is: "
                f"{student_subject.learning_goal or profile.learning_goal}."
            ),
            action_url=(
                f"{ali_chat_url}"
                f"?action={prompt_action}"
                f"&learning_subject="
                f"{student_subject.id}"
            ),
            student_subject=student_subject,
            progress_reward=2,
        )

        position += 1
        scheduled_minutes += duration
        remaining_minutes -= duration

        # Long plans mein focus break add hoga.
        if (
            scheduled_minutes >= 45
            and remaining_minutes >= 10
            and not any(
                task.task_type == "break"
                for task in tasks
            )
        ):
            break_duration = min(
                10,
                remaining_minutes,
            )

            _add_task(
                tasks,
                plan=plan,
                position=position,
                scheduled_minutes=scheduled_minutes,
                title="Focus Break",
                description=(
                    "Rest briefly before continuing "
                    "the next learning activity."
                ),
                task_type="break",
                duration_minutes=break_duration,
                priority=5,
                progress_reward=0,
            )

            position += 1
            scheduled_minutes += break_duration
            remaining_minutes -= break_duration

    # ========================================================
    # 3. Quiz-practice task when time is available
    # ========================================================

    if remaining_minutes >= 10:
        duration = min(
            15,
            remaining_minutes,
        )

        _add_task(
            tasks,
            plan=plan,
            position=position,
            scheduled_minutes=scheduled_minutes,
            title="Focused Quiz Practice",
            description=(
                "Attempt a quiz and identify concepts "
                "that need more revision."
            ),
            task_type="quiz_practice",
            duration_minutes=duration,
            priority=2,
            ali_prompt=(
                "Create a short practice quiz from my "
                "active subjects and weak concepts."
            ),
            action_url=quiz_list_url,
            progress_reward=1,
        )

        position += 1
        scheduled_minutes += duration
        remaining_minutes -= duration

    # ========================================================
    # 4. Teach-back task from remaining time
    # ========================================================

    if remaining_minutes >= 5:
        selected_subject = (
            student_subjects[0]
            if student_subjects
            else None
        )

        subject_name = (
            selected_subject.subject.name
            if selected_subject
            else "today's learning"
        )

        _add_task(
            tasks,
            plan=plan,
            position=position,
            scheduled_minutes=scheduled_minutes,
            title="ALI Teach Back Session",
            description=(
                "Explain what you learned to ALI and "
                "receive corrective feedback."
            ),
            task_type="teach_back",
            duration_minutes=remaining_minutes,
            priority=3,
            ali_prompt=(
                f"Start a teach-back session for "
                f"{subject_name}. Ask me to explain it, "
                "identify missing points, and correct "
                "my misconceptions."
            ),
            action_url=(
                f"{ali_chat_url}"
                f"?action=teach-back"
            ),
            student_subject=selected_subject,
            progress_reward=1,
        )

    # Student ke paas subjects na hon to bhi useful plan milega.
    if not tasks:
        _add_task(
            tasks,
            plan=plan,
            position=1,
            scheduled_minutes=0,
            title="Set Your First Learning Goal",
            description=(
                "Tell ALI what you want to learn so it "
                "can create a personalized plan."
            ),
            task_type="custom",
            duration_minutes=daily_minutes,
            priority=1,
            ali_prompt=(
                "Help me choose a learning subject and "
                "create a realistic learning goal."
            ),
            action_url=(
                f"{ali_chat_url}"
                f"?action=learning-goal"
            ),
            progress_reward=0,
        )

    StudyPlanTask.objects.bulk_create(
        tasks
    )

    plan.summary = (
        f"ALI created {len(tasks)} learning tasks "
        f"for approximately {daily_minutes} minutes."
    )

    plan.save(
        update_fields=(
            "summary",
            "updated_at",
        )
    )

    return plan