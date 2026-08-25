from django.utils import timezone

from quizzes.models import QuizAttempt
from results.models import Result
from students.models import StudentProfile, StudentSubject


def _percentage(score, total):
    if not total:
        return 0

    return round(
        (float(score) / float(total)) * 100,
        1,
    )


def _candidate(
    rank,
    key,
    label,
    level,
    title,
    description,
    prompt,
):
    return {
        "_rank": rank,
        "_key": key,
        "label": label,
        "level": level,
        "title": title,
        "description": description,
        "prompt": prompt,
    }


def build_ai_recommendations(user, limit=3):
    """
    Generate dashboard recommendations from real student data.

    Sources:
    - submitted quiz attempts;
    - published course results;
    - self-selected learning subjects and target dates.
    """

    profile = (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )

    candidates = []

    # --------------------------------------------------
    # Recent quiz performance
    # --------------------------------------------------
    quiz_attempts = (
        QuizAttempt.objects
        .filter(
            student=user,
            is_submitted=True,
        )
        .select_related(
            "quiz",
            "quiz__course",
        )
        .order_by("-submitted_at", "-started_at")[:12]
    )

    for attempt in quiz_attempts:
        percentage = _percentage(
            attempt.score,
            attempt.total_marks,
        )

        quiz_title = attempt.quiz.title
        course_title = attempt.quiz.course.title

        if percentage < 50:
            candidates.append(
                _candidate(
                    rank=100,
                    key=(
                        "quiz-urgent",
                        attempt.quiz_id,
                    ),
                    label="Focus",
                    level="high",
                    title=f"Revise {course_title}",
                    description=(
                        f"Your score in {quiz_title} "
                        f"was {percentage}%."
                    ),
                    prompt=(
                        f"I scored {percentage}% in "
                        f"'{quiz_title}' for {course_title}. "
                        "Identify likely weak areas, explain "
                        "them simply, and give me practice "
                        "questions."
                    ),
                )
            )
        elif percentage < 70:
            candidates.append(
                _candidate(
                    rank=82,
                    key=(
                        "quiz-review",
                        attempt.quiz_id,
                    ),
                    label="Review",
                    level="medium",
                    title=f"Practice {course_title}",
                    description=(
                        f"Your recent quiz score "
                        f"was {percentage}%."
                    ),
                    prompt=(
                        f"Help me improve in {course_title}. "
                        f"I scored {percentage}% in "
                        f"'{quiz_title}'. Give me a short "
                        "revision and a practice quiz."
                    ),
                )
            )
        elif percentage >= 85:
            candidates.append(
                _candidate(
                    rank=35,
                    key=(
                        "quiz-strong",
                        attempt.quiz_id,
                    ),
                    label="Strong",
                    level="good",
                    title=f"Advance in {course_title}",
                    description=(
                        f"You scored {percentage}%; "
                        "try a harder challenge."
                    ),
                    prompt=(
                        f"I scored {percentage}% in "
                        f"'{quiz_title}'. Give me an advanced "
                        f"{course_title} challenge with answers."
                    ),
                )
            )

    # --------------------------------------------------
    # Published course results
    # --------------------------------------------------
    if profile:
        course_results = (
            Result.objects
            .filter(
                student=profile,
                published=True,
            )
            .select_related("course")
            .order_by("-updated_at")[:10]
        )

        for result in course_results:
            percentage = result.percentage
            course_title = result.course.title

            if percentage < 50:
                candidates.append(
                    _candidate(
                        rank=110,
                        key=(
                            "result-urgent",
                            result.course_id,
                        ),
                        label="Urgent",
                        level="high",
                        title=f"Improve {course_title}",
                        description=(
                            f"Your published result is "
                            f"{percentage}% ({result.grade})."
                        ),
                        prompt=(
                            f"My result in {course_title} is "
                            f"{percentage}% with grade "
                            f"{result.grade}. Create a focused "
                            "improvement plan for me."
                        ),
                    )
                )
            elif percentage < 70:
                candidates.append(
                    _candidate(
                        rank=86,
                        key=(
                            "result-review",
                            result.course_id,
                        ),
                        label="Review",
                        level="medium",
                        title=f"Strengthen {course_title}",
                        description=(
                            f"Your course result is "
                            f"{percentage}%."
                        ),
                        prompt=(
                            f"Help me strengthen "
                            f"{course_title}. My current result "
                            f"is {percentage}%. Make a revision "
                            "plan with practice activities."
                        ),
                    )
                )
            elif percentage >= 85:
                candidates.append(
                    _candidate(
                        rank=32,
                        key=(
                            "result-strong",
                            result.course_id,
                        ),
                        label="Strong",
                        level="good",
                        title=f"Explore Advanced {course_title}",
                        description=(
                            f"Excellent result: {percentage}%."
                        ),
                        prompt=(
                            f"I achieved {percentage}% in "
                            f"{course_title}. Suggest the next "
                            "advanced topics I should learn."
                        ),
                    )
                )

        # ----------------------------------------------
        # Student-selected subjects
        # ----------------------------------------------
        student_subjects = (
            StudentSubject.objects
            .filter(
                student=profile,
                is_active=True,
            )
            .select_related("subject")
            .order_by("priority", "progress_percentage")[:12]
        )

        today = timezone.localdate()

        for item in student_subjects:
            subject_name = item.subject.name

            if item.target_date:
                days_left = (
                    item.target_date - today
                ).days

                if 0 <= days_left <= 7:
                    candidates.append(
                        _candidate(
                            rank=96,
                            key=(
                                "deadline",
                                item.id,
                            ),
                            label="Deadline",
                            level="high",
                            title=(
                                f"Focus on {subject_name}"
                            ),
                            description=(
                                f"Only {days_left} day"
                                f"{'' if days_left == 1 else 's'} "
                                "remain until your target."
                            ),
                            prompt=(
                                f"My {subject_name} target is "
                                f"in {days_left} days. My goal "
                                f"is: {item.learning_goal or 'improve quickly'}. "
                                "Create an urgent study plan."
                            ),
                        )
                    )

            if item.progress_percentage == 0:
                candidates.append(
                    _candidate(
                        rank=(
                            78
                            if item.priority <= 2
                            else 68
                        ),
                        key=("subject-start", item.id),
                        label="Start",
                        level="medium",
                        title=f"Start {subject_name}",
                        description=(
                            "This subject is ready in your "
                            "learning space."
                        ),
                        prompt=(
                            f"Start teaching me {subject_name}. "
                            f"My current level is "
                            f"{item.get_current_level_display()} "
                            f"and my goal is: "
                            f"{item.learning_goal or 'build a strong foundation'}."
                        ),
                    )
                )
            elif item.progress_percentage < 50:
                candidates.append(
                    _candidate(
                        rank=64,
                        key=("subject-continue", item.id),
                        label="Continue",
                        level="medium",
                        title=f"Continue {subject_name}",
                        description=(
                            f"You are {item.progress_percentage}% "
                            "through this learning goal."
                        ),
                        prompt=(
                            f"Continue my {subject_name} "
                            f"learning plan from "
                            f"{item.progress_percentage}% progress. "
                            f"My goal is: "
                            f"{item.learning_goal or 'master this subject'}."
                        ),
                    )
                )

    # Highest-priority unique recommendations first.
    candidates.sort(
        key=lambda item: item["_rank"],
        reverse=True,
    )

    recommendations = []
    seen_keys = set()

    for item in candidates:
        key = item.pop("_key")
        item.pop("_rank")

        if key in seen_keys:
            continue

        seen_keys.add(key)
        recommendations.append(item)

        if len(recommendations) >= limit:
            break

    # Friendly fallback for a new learner with no activity.
    if not recommendations:
        goal = (
            profile.learning_goal
            if profile and profile.learning_goal
            else "your first learning goal"
        )

        recommendations.append(
            {
                "label": "Start",
                "level": "good",
                "title": "Begin Learning with ALI",
                "description": (
                    "Ask a question or add a subject "
                    "to get personalized recommendations."
                ),
                "prompt": (
                    f"Help me start {goal}. Ask me a few "
                    "questions and create a learning plan."
                ),
            }
        )

    return recommendations