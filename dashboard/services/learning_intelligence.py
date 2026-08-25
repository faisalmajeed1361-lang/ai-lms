from collections import defaultdict

from django.db.models import Avg, Count, Sum

from quizzes.models import (
    QuizAttempt,
    StudentAnswer,
)
from students.models import (
    LearningActivity,
    StudentProfile,
    StudentSubject,
)


def _get_student_profile(user):
    return (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )


def build_learning_dna(user):
    """
    Student ke real quiz attempts, learning activities aur
    selected subjects se Learning DNA calculate karta hai.
    """

    profile = _get_student_profile(user)

    if profile is None:
        return {
            "profile": None,
            "subjects": [],
            "total_minutes": 0,
            "total_activities": 0,
            "quiz_accuracy": 0,
            "completed_quizzes": 0,
            "strongest_subject": None,
            "learning_style": "Not enough data",
        }

    subjects = list(
        StudentSubject.objects
        .filter(
            student=profile,
            is_active=True,
        )
        .select_related("subject")
        .annotate(
            activity_count=Count(
                "activities",
                distinct=True,
            ),
            studied_minutes=Sum(
                "activities__duration_minutes",
            ),
        )
        .order_by(
            "-progress_percentage",
            "priority",
        )
    )

    activity_summary = (
        LearningActivity.objects
        .filter(student=profile)
        .aggregate(
            total_minutes=Sum("duration_minutes"),
            total_activities=Count("id"),
        )
    )

    quiz_attempts = (
        QuizAttempt.objects
        .filter(
            student=user,
            is_submitted=True,
        )
    )

    completed_quizzes = quiz_attempts.count()

    quiz_totals = quiz_attempts.aggregate(
        total_score=Sum("score"),
        total_marks=Sum("total_marks"),
    )

    total_score = quiz_totals["total_score"] or 0
    total_marks = quiz_totals["total_marks"] or 0

    quiz_accuracy = (
        round((total_score / total_marks) * 100)
        if total_marks
        else 0
    )

    activity_types = (
        LearningActivity.objects
        .filter(student=profile)
        .values("activity_type")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    main_activity = (
        activity_types[0]["activity_type"]
        if activity_types
        else None
    )

    learning_style_labels = {
        "quiz": "Practice-based learner",
        "ali_chat": "Interactive learner",
        "notes": "Reading and writing learner",
        "practice": "Hands-on learner",
        "topic": "Concept-focused learner",
        "study_session": "Structured learner",
    }

    learning_style = learning_style_labels.get(
        main_activity,
        "Learning profile is developing",
    )

    strongest_subject = subjects[0] if subjects else None

    return {
        "profile": profile,
        "subjects": subjects,
        "total_minutes": (
            activity_summary["total_minutes"] or 0
        ),
        "total_activities": (
            activity_summary["total_activities"] or 0
        ),
        "quiz_accuracy": quiz_accuracy,
        "completed_quizzes": completed_quizzes,
        "strongest_subject": strongest_subject,
        "learning_style": learning_style,
    }


def build_misconceptions(user):
    """
    Wrong quiz answers ko concepts ke hisab se group karta hai.
    """

    wrong_answers = (
        StudentAnswer.objects
        .filter(
            attempt__student=user,
            attempt__is_submitted=True,
            is_graded=True,
            is_correct=False,
        )
        .select_related(
            "question",
            "question__concept",
            "question__quiz",
            "question__quiz__course",
        )
        .order_by("-created_at")
    )

    grouped = defaultdict(
        lambda: {
            "concept_name": "",
            "course_name": "",
            "wrong_count": 0,
            "questions": [],
            "priority": "Low",
        }
    )

    for answer in wrong_answers:
        question = answer.question

        concept_name = (
            question.concept.name
            if question.concept
            else question.question[:70]
        )

        course_name = question.quiz.course.title

        key = (
            question.concept_id
            if question.concept_id
            else f"question-{question.id}"
        )

        item = grouped[key]

        item["concept_name"] = concept_name
        item["course_name"] = course_name
        item["wrong_count"] += 1

        item["questions"].append(
            {
                "question": question.question,
                "student_answer": (
                    answer.written_answer
                    or answer.selected_answer
                    or "No answer"
                ),
                "correct_answer": (
                    question.model_answer
                    or question.correct_answer
                    or "Teacher review required"
                ),
                "teacher_feedback": (
                    answer.teacher_feedback
                    or answer.ali_feedback
                ),
            }
        )

    misconceptions = list(grouped.values())

    for item in misconceptions:
        if item["wrong_count"] >= 3:
            item["priority"] = "High"
        elif item["wrong_count"] == 2:
            item["priority"] = "Medium"
        else:
            item["priority"] = "Low"

    misconceptions.sort(
        key=lambda item: item["wrong_count"],
        reverse=True,
    )

    return misconceptions


def build_skill_passport(user):
    """
    StudentSubject progress aur quiz performance se
    student ka skill passport create karta hai.
    """

    profile = _get_student_profile(user)

    if profile is None:
        return {
            "profile": None,
            "skills": [],
            "average_progress": 0,
            "earned_badges": 0,
            "total_skills": 0,
        }

    student_subjects = list(
        StudentSubject.objects
        .filter(
            student=profile,
            is_active=True,
        )
        .select_related("subject")
        .annotate(
            activity_count=Count(
                "activities",
                distinct=True,
            ),
            studied_minutes=Sum(
                "activities__duration_minutes",
            ),
        )
        .order_by("-progress_percentage")
    )

    skills = []

    for student_subject in student_subjects:
        progress = student_subject.progress_percentage

        if progress >= 90:
            rank = "Master"
            badge = "🏆"
        elif progress >= 70:
            rank = "Advanced"
            badge = "🥇"
        elif progress >= 40:
            rank = "Intermediate"
            badge = "🥈"
        elif progress > 0:
            rank = "Beginner"
            badge = "🥉"
        else:
            rank = "Not Started"
            badge = "🔒"

        skills.append(
            {
                "name": student_subject.subject.name,
                "progress": progress,
                "rank": rank,
                "badge": badge,
                "level": (
                    student_subject
                    .get_current_level_display()
                ),
                "activities": (
                    student_subject.activity_count or 0
                ),
                "minutes": (
                    student_subject.studied_minutes or 0
                ),
                "earned": progress >= 40,
            }
        )

    average_progress = (
        round(
            sum(
                skill["progress"]
                for skill in skills
            ) / len(skills)
        )
        if skills
        else 0
    )

    earned_badges = sum(
        1 for skill in skills
        if skill["earned"]
    )

    return {
        "profile": profile,
        "skills": skills,
        "average_progress": average_progress,
        "earned_badges": earned_badges,
        "total_skills": len(skills),
    }