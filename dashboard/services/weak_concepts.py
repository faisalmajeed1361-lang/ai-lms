from collections import defaultdict

from quizzes.models import StudentAnswer


def _priority_data(accuracy, wrong_count):
    """
    Accuracy aur repeated mistakes ke mutabiq
    priority aur CSS classes return karta hai.
    """

    if accuracy < 40 or wrong_count >= 4:
        return {
            "priority": "High Priority",
            "priority_level": "high",
            "icon_class": "weak-icon-red",
            "progress_class": "weak-progress-red",
            "status_class": "weak-status-high",
        }

    if accuracy < 60 or wrong_count >= 3:
        return {
            "priority": "High Priority",
            "priority_level": "high",
            "icon_class": "weak-icon-orange",
            "progress_class": "weak-progress-orange",
            "status_class": "weak-status-high",
        }

    if accuracy < 70 or wrong_count >= 2:
        return {
            "priority": "Medium Priority",
            "priority_level": "medium",
            "icon_class": "weak-icon-yellow",
            "progress_class": "weak-progress-yellow",
            "status_class": "weak-status-medium",
        }

    return {
        "priority": "Low Priority",
        "priority_level": "low",
        "icon_class": "weak-icon-green",
        "progress_class": "weak-progress-green",
        "status_class": "weak-status-low",
    }


def build_weak_concepts(user, limit=4):
    """
    Student ke graded quiz answers se weak concepts
    calculate karta hai.

    Sirf woh questions use honge jin ke saath
    LearningConcept linked ho.
    """

    answers = (
        StudentAnswer.objects
        .filter(
            attempt__student=user,
            attempt__is_submitted=True,
            is_graded=True,
            question__concept__isnull=False,
            question__concept__is_active=True,
        )
        .select_related(
            "question",
            "question__concept",
            "question__concept__topic",
            "question__concept__topic__module",
            "question__concept__topic__module__course",
        )
        .order_by("-attempt__submitted_at")
    )

    concept_data = defaultdict(
        lambda: {
            "concept": None,
            "question_count": 0,
            "correct_count": 0,
            "wrong_count": 0,
            "marks_awarded": 0,
            "possible_marks": 0,
        }
    )

    for answer in answers:
        concept = answer.question.concept
        data = concept_data[concept.id]

        data["concept"] = concept
        data["question_count"] += 1
        data["marks_awarded"] += int(
            answer.marks_awarded or 0
        )
        data["possible_marks"] += int(
            answer.question.marks or 0
        )

        if answer.is_correct:
            data["correct_count"] += 1
        else:
            data["wrong_count"] += 1

    weak_concepts = []

    for data in concept_data.values():
        concept = data["concept"]
        possible_marks = data["possible_marks"]

        if possible_marks:
            accuracy = round(
                (
                    data["marks_awarded"]
                    / possible_marks
                ) * 100
            )
        else:
            accuracy = 0

        # Concept tabhi weak hoga jab score uske
        # mastery threshold se kam ho.
        if accuracy >= concept.mastery_threshold:
            continue

        priority = _priority_data(
            accuracy,
            data["wrong_count"],
        )

        course = concept.course
        topic = concept.topic

        description = (
            f"You answered {data['wrong_count']} of "
            f"{data['question_count']} assessed questions "
            f"incorrectly in this concept."
        )

        prompt = (
            f"Teach me the weak concept '{concept.name}' "
            f"from topic '{topic.title}' in "
            f"{course.title}. My current accuracy is "
            f"{accuracy}% and the mastery target is "
            f"{concept.mastery_threshold}%. Explain it "
            "simply with examples, identify my likely "
            "misconceptions, and then give me five "
            "practice questions."
        )

        weak_concepts.append(
            {
                "id": concept.id,
                "name": concept.name,
                "description": description,
                "accuracy": accuracy,
                "mastery_threshold": (
                    concept.mastery_threshold
                ),
                "question_count": (
                    data["question_count"]
                ),
                "correct_count": (
                    data["correct_count"]
                ),
                "wrong_count": (
                    data["wrong_count"]
                ),
                "course_title": course.title,
                "course_code": course.code,
                "topic_title": topic.title,
                "prompt": prompt,
                **priority,
            }
        )

    # Lowest accuracy and highest number of mistakes
    # ko sabse pehle show karein.
    weak_concepts.sort(
        key=lambda item: (
            item["accuracy"],
            -item["wrong_count"],
        )
    )

    return weak_concepts[:limit]


def build_weak_concept_recommendation(weak_concepts):
    """
    Dashboard ke bottom par short ALI recommendation.
    """

    if not weak_concepts:
        return None

    first = weak_concepts[0]

    if len(weak_concepts) == 1:
        return (
            f"Start with a 15-minute revision of "
            f"{first['name']}, then attempt five "
            "practice questions with ALI."
        )

    second = weak_concepts[1]

    return (
        f"First revise {first['name']}, then practice "
        f"{second['name']}. These currently need the "
        "most attention."
    )