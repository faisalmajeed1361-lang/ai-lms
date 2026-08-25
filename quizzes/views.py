from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone

from courses.models import Enrollment
from notifications.models import Notification
from students.models import StudentProfile
from django.views.decorators.http import require_POST

from .forms import QuizCreateForm, QuizQuestionForm
from .models import (
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudentAnswer,
)
from .services.progress import (
    record_quiz_learning_activity,
)


def is_teacher(user):
    return (
        getattr(user, "role", None) == "teacher"
        or user.is_staff
        or user.is_superuser
    )


def is_student(user):
    return (
        getattr(user, "role", None) == "student"
    )


@login_required
def create_quiz(request):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can create quizzes.",
        )
        return redirect("student_dashboard")

    if request.method == "POST":
        form = QuizCreateForm(
            request.POST,
            teacher=request.user,
        )

        if form.is_valid():
            quiz = form.save(commit=False)
            quiz.teacher = request.user
            quiz.save()

            if quiz.status == "published":
                enrollments = (
                    Enrollment.objects
                    .filter(course=quiz.course)
                    .select_related(
                        "student",
                        "student__user",
                    )
                )

                notifications = [
                    Notification(
                        user=enrollment.student.user,
                        notification_type="quiz",
                        title="New Quiz",
                        message=(
                            f'A new quiz "{quiz.title}" '
                            f"is available for "
                            f"{quiz.course.code}."
                        ),
                        link="/quizzes/student/",
                    )
                    for enrollment in enrollments
                ]

                if notifications:
                    Notification.objects.bulk_create(
                        notifications
                    )

            messages.success(
                request,
                (
                    f'Quiz "{quiz.title}" created '
                    f"successfully as "
                    f"{quiz.get_status_display()}."
                ),
            )
            return redirect("teacher_quiz_list")
    else:
        form = QuizCreateForm(
            teacher=request.user
        )

    return render(
        request,
        "quizzes/create_quiz.html",
        {"form": form},
    )


@login_required
def teacher_quiz_list(request):
    if not is_teacher(request.user):
        return redirect("student_dashboard")

    quizzes = (
        Quiz.objects
        .filter(teacher=request.user)
        .select_related("course")
        .prefetch_related("questions")
    )

    pending_grading_count = (
        QuizAttempt.objects
        .filter(
            quiz__teacher=request.user,
            is_submitted=True,
            requires_manual_grading=True,
            is_fully_graded=False,
        )
        .count()
    )

    return render(
        request,
        "quizzes/teacher_quiz_list.html",
        {
            "quizzes": quizzes,
            "pending_grading_count": (
                pending_grading_count
            ),
        },
    )

@login_required
def manage_questions(request, quiz_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can manage quiz questions.",
        )
        return redirect("student_dashboard")

    quiz = get_object_or_404(
        Quiz.objects.select_related("course"),
        id=quiz_id,
        teacher=request.user,
    )

    questions = (
        QuizQuestion.objects
        .filter(quiz=quiz)
        .select_related(
            "concept",
            "concept__topic",
            "concept__topic__module",
        )
        .order_by("id")
    )

    current_marks = sum(
        question.marks
        for question in questions
    )

    if request.method == "POST":
        form = QuizQuestionForm(
            request.POST,
            quiz=quiz,
        )

        if form.is_valid():
            question_marks = (
                form.cleaned_data["marks"]
            )

            remaining_marks = (
                quiz.total_marks
                - current_marks
            )

            if question_marks > remaining_marks:
                form.add_error(
                    "marks",
                    (
                        f"Only {remaining_marks} marks "
                        "are remaining for this quiz."
                    ),
                )

            else:
                question = form.save(
                    commit=False
                )

                question.quiz = quiz
                question.save()

                messages.success(
                    request,
                    (
                        f"{question.get_question_type_display()} "
                        "added successfully."
                    ),
                )

                return redirect(
                    "manage_questions",
                    quiz_id=quiz.id,
                )

    else:
        form = QuizQuestionForm(
            quiz=quiz,
        )

    # Reload after POST processing.
    questions = (
        QuizQuestion.objects
        .filter(quiz=quiz)
        .select_related(
            "concept",
            "concept__topic",
            "concept__topic__module",
        )
        .order_by("id")
    )

    total_question_marks = sum(
        question.marks
        for question in questions
    )

    remaining_marks = max(
        0,
        quiz.total_marks
        - total_question_marks,
    )

    return render(
        request,
        "quizzes/manage_questions.html",
        {
            "quiz": quiz,
            "form": form,
            "questions": questions,
            "total_question_marks": (
                total_question_marks
            ),
            "remaining_marks": (
                remaining_marks
            ),
        },
    )

@login_required
def student_quiz_list(request):
    if not is_student(request.user):
        return redirect("teacher_dashboard")

    student_profile = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    if student_profile is None:
        messages.error(
            request,
            "Student profile not found.",
        )
        return redirect("student_dashboard")

    enrolled_course_ids = (
        Enrollment.objects
        .filter(student=student_profile)
        .values_list("course_id", flat=True)
    )

    quizzes = (
        Quiz.objects
        .filter(
            course_id__in=enrolled_course_ids,
            status="published",
        )
        .select_related("course")
        .prefetch_related("questions")
    )

    attempt_map = {
        attempt.quiz_id: attempt
        for attempt in QuizAttempt.objects.filter(
            student=request.user
        )
    }

    quiz_data = [
        {
            "quiz": quiz,
            "attempt": attempt_map.get(quiz.id),
            "question_count": (
                quiz.questions.count()
            ),
        }
        for quiz in quizzes
    ]

    return render(
        request,
        "quizzes/student_quiz_list.html",
        {
            "quiz_data": quiz_data,
            "active_page": "quizzes",
        },
    )

@login_required
def student_quiz_result(request, attempt_id):
    """
    Student apna submitted quiz result, answers,
    teacher feedback aur ALI feedback dekh sakta hai.
    """

    if not is_student(request.user):
        return redirect("teacher_dashboard")

    attempt = get_object_or_404(
        QuizAttempt.objects.select_related(
            "quiz",
            "quiz__course",
            "quiz__teacher",
        ),
        id=attempt_id,
        student=request.user,
        is_submitted=True,
    )

    answers = (
        StudentAnswer.objects
        .filter(attempt=attempt)
        .select_related(
            "question",
            "question__concept",
        )
        .order_by("question__id")
    )

    pending_answer_count = (
        answers
        .filter(is_graded=False)
        .count()
    )

    is_result_final = (
        attempt.is_fully_graded
        and pending_answer_count == 0
    )

    percentage = attempt.percentage

    if percentage >= 85:
        performance_label = "Excellent"
        performance_class = "excellent"
    elif percentage >= 70:
        performance_label = "Good"
        performance_class = "good"
    elif percentage >= 50:
        performance_label = "Passed"
        performance_class = "passed"
    else:
        performance_label = "Needs Improvement"
        performance_class = "improve"

    return render(
        request,
        "quizzes/student_quiz_result.html",
        {
            "attempt": attempt,
            "quiz": attempt.quiz,
            "answers": answers,
            "percentage": percentage,
            "is_result_final": is_result_final,
            "pending_answer_count": (
                pending_answer_count
            ),
            "performance_label": (
                performance_label
            ),
            "performance_class": (
                performance_class
            ),
            "active_page": "quizzes",
        },
    )

@login_required
def start_quiz(request, quiz_id):
    if not is_student(request.user):
        return redirect("teacher_dashboard")

    student_profile = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    if student_profile is None:
        messages.error(
            request,
            "Student profile not found.",
        )
        return redirect("student_dashboard")

    quiz = get_object_or_404(
        Quiz.objects.select_related("course"),
        id=quiz_id,
        status="published",
    )

    is_enrolled = Enrollment.objects.filter(
        student=student_profile,
        course=quiz.course,
    ).exists()

    if not is_enrolled:
        messages.error(
            request,
            "You are not enrolled in this course.",
        )
        return redirect("student_quiz_list")

    if not quiz.questions.exists():
        messages.error(
            request,
            "This quiz has no questions yet.",
        )
        return redirect("student_quiz_list")

    existing_attempt = (
        QuizAttempt.objects
        .filter(
            quiz=quiz,
            student=request.user,
        )
        .first()
    )

    if (
        existing_attempt
        and existing_attempt.is_submitted
    ):
        messages.info(
            request,
            "You have already submitted this quiz.",
        )
        return redirect("student_quiz_list")

    attempt, _ = (
        QuizAttempt.objects.get_or_create(
            quiz=quiz,
            student=request.user,
            defaults={
                "total_marks": quiz.total_marks,
            },
        )
    )

    return render(
        request,
        "quizzes/attempt_quiz.html",
        {
            "quiz": quiz,
            "attempt": attempt,
            "questions": (
            quiz.questions
            .select_related("concept")
            .order_by("id")
),
            "duration_seconds": (
                quiz.duration_minutes * 60
            ),
            "active_page": "quizzes",
        },
    )


@login_required
@transaction.atomic
def submit_quiz(request, quiz_id):
    if request.method != "POST":
        return redirect(
            "start_quiz",
            quiz_id=quiz_id,
        )

    if not is_student(request.user):
        return redirect("teacher_dashboard")

    quiz = get_object_or_404(
        Quiz.objects.select_related("course"),
        id=quiz_id,
        status="published",
    )

    # Prevent duplicate submissions.
    attempt = (
        QuizAttempt.objects
        .select_for_update()
        .filter(
            quiz=quiz,
            student=request.user,
        )
        .first()
    )

    if attempt is None:
        messages.error(
            request,
            "Quiz attempt was not found.",
        )
        return redirect("student_quiz_list")

    if attempt.is_submitted:
        messages.info(
            request,
            "This quiz has already been submitted.",
        )
        return redirect("student_quiz_list")

    score = 0
    has_manual_questions = False

    questions = (
        quiz.questions
        .select_related("concept")
        .order_by("id")
    )

    for question in questions:
        field_name = (
            f"question_{question.id}"
        )

        # ====================================================
        # MCQ and True/False:
        # automatically graded
        # ====================================================

        if question.question_type in {
            "mcq",
            "true_false",
        }:
            selected_answer = str(
                request.POST.get(
                    field_name,
                    "",
                )
            ).strip().upper()

            is_correct = (
                selected_answer
                in {"A", "B", "C", "D"}
                and selected_answer
                == question.correct_answer
            )

            marks_awarded = (
                question.marks
                if is_correct
                else 0
            )

            StudentAnswer.objects.update_or_create(
                attempt=attempt,
                question=question,
                defaults={
                    "selected_answer": (
                        selected_answer
                    ),
                    "written_answer": "",
                    "uploaded_answer": None,
                    "is_correct": is_correct,
                    "marks_awarded": (
                        marks_awarded
                    ),
                    "is_graded": True,
                    "graded_at": timezone.now(),
                },
            )

            score += marks_awarded
            continue

        # ====================================================
        # File upload question:
        # requires teacher review
        # ====================================================

        if question.question_type == "file_upload":
            uploaded_file = (
                request.FILES.get(
                    field_name
                )
            )

            StudentAnswer.objects.update_or_create(
                attempt=attempt,
                question=question,
                defaults={
                    "selected_answer": "",
                    "written_answer": "",
                    "uploaded_answer": (
                        uploaded_file
                    ),
                    "is_correct": False,
                    "marks_awarded": 0,
                    "is_graded": False,
                    "graded_by": None,
                    "graded_at": None,
                },
            )

            has_manual_questions = True
            continue

        # ====================================================
        # Short, long and numerical answers:
        # saved for ALI suggestion and teacher review
        # ====================================================

        written_answer = str(
            request.POST.get(
                field_name,
                "",
            )
        ).strip()

        StudentAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                "selected_answer": "",
                "written_answer": (
                    written_answer
                ),
                "uploaded_answer": None,
                "is_correct": False,
                "marks_awarded": 0,
                "is_graded": False,
                "graded_by": None,
                "graded_at": None,
            },
        )

        has_manual_questions = True

    # ========================================================
    # Save attempt
    # ========================================================

    attempt.score = score
    attempt.total_marks = quiz.total_marks
    attempt.is_submitted = True
    attempt.submitted_at = timezone.now()

    attempt.requires_manual_grading = (
        has_manual_questions
    )

    attempt.is_fully_graded = (
        not has_manual_questions
    )

    attempt.save(
        update_fields=(
            "score",
            "total_marks",
            "is_submitted",
            "submitted_at",
            "requires_manual_grading",
            "is_fully_graded",
        )
    )

    # ========================================================
    # Update progress only when complete quiz is graded.
    #
    # Subjective quiz progress will be recorded after
    # teacher completes manual grading.
    # ========================================================

    progress_awarded = 0

    if not has_manual_questions:
        progress_result = (
            record_quiz_learning_activity(
                user=request.user,
                attempt=attempt,
            )
        )

        progress_awarded = (
            progress_result.get(
                "progress_awarded",
                0,
            )
        )

    # ========================================================
    # Result message
    # ========================================================

    if has_manual_questions:
        result_message = (
            f'Quiz "{quiz.title}" submitted successfully. '
            f"Your automatically graded score is "
            f"{score}/{quiz.total_marks}. "
            "Written or uploaded answers are pending "
            "teacher review."
        )

    else:
        progress_message = (
            f" Subject progress "
            f"+{progress_awarded}%."
            if progress_awarded
            else ""
        )

        result_message = (
            f'Quiz "{quiz.title}" submitted successfully. '
            f"Your score is "
            f"{score}/{quiz.total_marks}."
            f"{progress_message}"
        )

    messages.success(
        request,
        result_message,
    )

    return redirect(
        "student_quiz_list"
    )

@login_required
def pending_quiz_grading(request):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can review quiz answers."
        )
        return redirect("student_dashboard")

    pending_attempts = (
        QuizAttempt.objects
        .filter(
            quiz__teacher=request.user,
            is_submitted=True,
            answers__is_graded=False,
        )
        .select_related(
            "quiz",
            "quiz__course",
            "student",
        )
        .prefetch_related(
            "answers",
            "answers__question",
            "answers__question__concept",
        )
        .distinct()
        .order_by("-submitted_at")
    )

    return render(
        request,
        "quizzes/pending_quiz_grading.html",
        {
            "pending_attempts": pending_attempts,
        },
    )

@login_required
@transaction.atomic
def grade_quiz_attempt(request, attempt_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can grade quiz answers.",
        )
        return redirect("student_dashboard")

    attempt = get_object_or_404(
        QuizAttempt.objects
        .select_for_update()
        .select_related(
            "quiz",
            "quiz__course",
            "student",
        ),
        id=attempt_id,
        quiz__teacher=request.user,
        is_submitted=True,
    )

    answers = (
        StudentAnswer.objects
        .filter(attempt=attempt)
        .select_related(
            "question",
            "question__concept",
        )
        .order_by("question__id")
    )

    manual_answers = [
        answer
        for answer in answers
        if answer.question.requires_manual_grading
    ]

    if request.method == "POST":
        validation_failed = False

        for answer in manual_answers:
            marks_field = (
                f"marks_{answer.id}"
            )

            feedback_field = (
                f"feedback_{answer.id}"
            )

            marks_value = str(
                request.POST.get(
                    marks_field,
                    "",
                )
            ).strip()

            teacher_feedback = str(
                request.POST.get(
                    feedback_field,
                    "",
                )
            ).strip()

            try:
                marks_awarded = int(
                    marks_value
                )
            except (TypeError, ValueError):
                messages.error(
                    request,
                    (
                        f"Enter valid marks for "
                        f"Question {answer.question.id}."
                    ),
                )

                validation_failed = True
                break

            if (
                marks_awarded < 0
                or marks_awarded
                > answer.question.marks
            ):
                messages.error(
                    request,
                    (
                        f"Marks for Question "
                        f"{answer.question.id} must be "
                        f"between 0 and "
                        f"{answer.question.marks}."
                    ),
                )

                validation_failed = True
                break

            answer.marks_awarded = (
                marks_awarded
            )

            answer.teacher_feedback = (
                teacher_feedback
            )

            answer.is_graded = True
            answer.graded_by = request.user
            answer.graded_at = timezone.now()

            answer.save(
                update_fields=(
                    "marks_awarded",
                    "teacher_feedback",
                    "is_graded",
                    "graded_by",
                    "graded_at",
                    "updated_at",
                )
            )

        if not validation_failed:
            # Refresh all answers after grading.
            final_answers = (
                StudentAnswer.objects
                .filter(attempt=attempt)
            )

            all_answers_graded = all(
                answer.is_graded
                for answer in final_answers
            )

            if not all_answers_graded:
                messages.error(
                    request,
                    (
                        "Some answers are still not graded."
                    ),
                )

            else:
                final_score = sum(
                    answer.marks_awarded
                    for answer in final_answers
                )

                # Final score must never exceed
                # the quiz total.
                final_score = min(
                    final_score,
                    attempt.quiz.total_marks,
                )

                attempt.score = final_score
                attempt.is_fully_graded = True
                attempt.requires_manual_grading = False

                attempt.save(
                    update_fields=(
                        "score",
                        "is_fully_graded",
                        "requires_manual_grading",
                    )
                )

                # Update student learning progress only
                # after final teacher grading.
                progress_result = (
                    record_quiz_learning_activity(
                        user=attempt.student,
                        attempt=attempt,
                    )
                )

                Notification.objects.create(
                    user=attempt.student,
                    notification_type="quiz",
                    title="Quiz Graded",
                    message=(
                        f'Your quiz "{attempt.quiz.title}" '
                        f"has been graded. Final score: "
                        f"{attempt.score}/"
                        f"{attempt.total_marks}."
                    ),
                    link="/quizzes/student/",
                )

                progress_awarded = (
                    progress_result.get(
                        "progress_awarded",
                        0,
                    )
                )

                progress_message = (
                    f" Student progress "
                    f"+{progress_awarded}%."
                    if progress_awarded
                    else ""
                )

                messages.success(
                    request,
                    (
                        f'Quiz "{attempt.quiz.title}" '
                        f"graded successfully. "
                        f"Final score: "
                        f"{attempt.score}/"
                        f"{attempt.total_marks}."
                        f"{progress_message}"
                    ),
                )

                return redirect(
                    "pending_quiz_grading"
                )

    return render(
        request,
        "quizzes/grade_quiz_attempt.html",
        {
            "attempt": attempt,
            "answers": answers,
            "manual_answers": manual_answers,
        },
    )

@login_required
def delete_quiz(request, quiz_id):
    if not is_teacher(request.user):
        return redirect("student_dashboard")

    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        teacher=request.user,
    )
    quiz.delete()

    messages.success(
        request,
        "Quiz deleted successfully.",
    )
    return redirect("teacher_quiz_list")
# ============================================================
# Publish Quiz
# ============================================================

@login_required
@require_POST
@transaction.atomic
def publish_quiz(request, quiz_id):

    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can publish quizzes.",
        )

        return redirect("student_dashboard")

    quiz = get_object_or_404(
        Quiz.objects.select_for_update(),
        id=quiz_id,
        teacher=request.user,
    )

    questions = quiz.questions.all()

    question_count = questions.count()

    total_question_marks = sum(
        question.marks
        for question in questions
    )

    # Quiz mein kam az kam aik question hona chahiye.
    if question_count == 0:
        messages.error(
            request,
            (
                "Quiz publish nahi ho sakta. "
                "Pehle kam az kam aik question add karein."
            ),
        )

        return redirect(
            "manage_questions",
            quiz_id=quiz.id,
        )

    # Questions ke total marks quiz ke total marks
    # ke exactly barabar hone chahiye.
    if total_question_marks != quiz.total_marks:

        remaining_marks = (
            quiz.total_marks
            - total_question_marks
        )

        if remaining_marks > 0:
            error_message = (
                f"Quiz publish nahi ho sakta. "
                f"{remaining_marks} marks abhi remaining hain."
            )
        else:
            error_message = (
                "Quiz publish nahi ho sakta. "
                "Question marks quiz total marks se "
                "zyada hain."
            )

        messages.error(
            request,
            error_message,
        )

        return redirect(
            "manage_questions",
            quiz_id=quiz.id,
        )

    # Pehle se published quiz ko dobara publish na karein.
    if quiz.status == "published":
        messages.info(
            request,
            (
                f'Quiz "{quiz.title}" pehle se '
                "published hai."
            ),
        )

        return redirect(
            "teacher_quiz_list",
        )

    # Quiz publish karein.
    quiz.status = "published"

    quiz.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    # ========================================================
    # Enrolled students ko notification
    # ========================================================

    enrollments = (
        Enrollment.objects
        .filter(course=quiz.course)
        .select_related(
            "student",
            "student__user",
        )
    )

    notifications = []

    for enrollment in enrollments:

        student_user = (
            enrollment.student.user
        )

        notifications.append(
            Notification(
                user=student_user,
                notification_type="quiz",
                title="New Quiz Published",
                message=(
                    f'Quiz "{quiz.title}" has been '
                    f"published for "
                    f"{quiz.course.code} — "
                    f"{quiz.course.title}."
                ),
                link="/quizzes/student/",
            )
        )

    if notifications:
        Notification.objects.bulk_create(
            notifications
        )

    messages.success(
        request,
        (
            f'Quiz "{quiz.title}" successfully '
            f"published. "
            f"{len(notifications)} enrolled "
            f"student(s) notified."
        ),
    )

    return redirect(
        "teacher_quiz_list",
    )# ============================================================
# Publish Quiz
# ============================================================

@login_required
@require_POST
@transaction.atomic
def publish_quiz(request, quiz_id):

    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can publish quizzes.",
        )

        return redirect("student_dashboard")

    quiz = get_object_or_404(
        Quiz.objects.select_for_update(),
        id=quiz_id,
        teacher=request.user,
    )

    questions = quiz.questions.all()

    question_count = questions.count()

    total_question_marks = sum(
        question.marks
        for question in questions
    )

    # Quiz mein kam az kam aik question hona chahiye.
    if question_count == 0:
        messages.error(
            request,
            (
                "Quiz publish nahi ho sakta. "
                "Pehle kam az kam aik question add karein."
            ),
        )

        return redirect(
            "manage_questions",
            quiz_id=quiz.id,
        )

    # Questions ke total marks quiz ke total marks
    # ke exactly barabar hone chahiye.
    if total_question_marks != quiz.total_marks:

        remaining_marks = (
            quiz.total_marks
            - total_question_marks
        )

        if remaining_marks > 0:
            error_message = (
                f"Quiz publish nahi ho sakta. "
                f"{remaining_marks} marks abhi remaining hain."
            )
        else:
            error_message = (
                "Quiz publish nahi ho sakta. "
                "Question marks quiz total marks se "
                "zyada hain."
            )

        messages.error(
            request,
            error_message,
        )

        return redirect(
            "manage_questions",
            quiz_id=quiz.id,
        )

    # Pehle se published quiz ko dobara publish na karein.
    if quiz.status == "published":
        messages.info(
            request,
            (
                f'Quiz "{quiz.title}" pehle se '
                "published hai."
            ),
        )

        return redirect(
            "teacher_quiz_list",
        )

    # Quiz publish karein.
    quiz.status = "published"

    quiz.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    # ========================================================
    # Enrolled students ko notification
    # ========================================================

    enrollments = (
        Enrollment.objects
        .filter(course=quiz.course)
        .select_related(
            "student",
            "student__user",
        )
    )

    notifications = []

    for enrollment in enrollments:

        student_user = (
            enrollment.student.user
        )

        notifications.append(
            Notification(
                user=student_user,
                notification_type="quiz",
                title="New Quiz Published",
                message=(
                    f'Quiz "{quiz.title}" has been '
                    f"published for "
                    f"{quiz.course.code} — "
                    f"{quiz.course.title}."
                ),
                link="/quizzes/student/",
            )
        )

    if notifications:
        Notification.objects.bulk_create(
            notifications
        )

    messages.success(
        request,
        (
            f'Quiz "{quiz.title}" successfully '
            f"published. "
            f"{len(notifications)} enrolled "
            f"student(s) notified."
        ),
    )

    return redirect(
        "teacher_quiz_list",
    )