from decimal import Decimal, InvalidOperation
from django.db.models import Prefetch

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone
from django.views.decorators.http import require_POST

from courses.models import Course, Enrollment
from notifications.models import Notification
from students.models import StudentProfile

from .forms import AssignmentCreateForm
from .models import (
    Assignment,
    AssignmentSubmission,
    MAX_ASSIGNMENT_FILE_SIZE,
)


def _is_teacher(user):
    return (
        user.is_authenticated
        and getattr(user, "role", None) == "teacher"
    )


def _is_student(user):
    return (
        user.is_authenticated
        and getattr(user, "role", None) == "student"
    )


@login_required
def create_assignment(request):
    """
    Teacher sirf assignment ka topic aur instructions
    create karega. Teacher file upload nahi karega.
    """

    if not _is_teacher(request.user):
        messages.error(
            request,
            "Sirf teacher assignment create kar sakta hai.",
        )
        return redirect("student_dashboard")

    teacher_courses = (
        Course.objects
        .filter(teacher=request.user)
        .order_by("code")
    )

    if request.method == "POST":
        form = AssignmentCreateForm(
            request.POST,
        )

        form.fields["course"].queryset = (
            teacher_courses
        )

        if form.is_valid():
            assignment = form.save(
                commit=False,
            )

            assignment.created_by = request.user
            assignment.save()

            enrollments = (
                Enrollment.objects
                .filter(course=assignment.course)
                .select_related("student__user")
            )

            notifications = []

            for enrollment in enrollments:
                notifications.append(
                    Notification(
                        user=enrollment.student.user,
                        notification_type="assignment",
                        title="New Assignment",
                        message=(
                            f"New assignment "
                            f"'{assignment.title}' "
                            f"has been created for "
                            f"{assignment.course.code}."
                        ),
                        link="/assignments/student/",
                    )
                )

            if notifications:
                Notification.objects.bulk_create(
                    notifications
                )

            messages.success(
                request,
                "Assignment successfully create ho gayi.",
            )

            return redirect(
                "course_assignments",
                course_id=assignment.course_id,
            )
    else:
        form = AssignmentCreateForm()

        form.fields["course"].queryset = (
            teacher_courses
        )

    return render(
        request,
        "assignments/create_assignment.html",
        {
            "form": form,
        },
    )


@login_required
def course_assignments(request, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
    )

    is_teacher = (
        request.user.role == "teacher"
        and course.teacher_id == request.user.id
    )

    is_student = False
    student = None

    if request.user.role == "student":
        student = StudentProfile.objects.filter(
            user=request.user,
        ).first()

        if student:
            is_student = Enrollment.objects.filter(
                student=student,
                course=course,
            ).exists()

    if not is_teacher and not is_student:
        messages.error(
            request,
            "Aap ko is course ki assignments dekhne ki permission nahi hai.",
        )

        if request.user.role == "teacher":
            return redirect("teacher_dashboard")

        return redirect("student_assignments")

    assignments = (
        Assignment.objects
        .filter(course=course)
        .select_related("course", "created_by")
        .order_by(
            "-created_at",
            "-assignment_number",
        )
    )

    submission_map = {}

    if student:
        submissions = (
            AssignmentSubmission.objects
            .filter(
                student=student,
                assignment__course=course,
            )
            .select_related("assignment")
        )

        submission_map = {
            submission.assignment_id: submission
            for submission in submissions
        }

    assignment_data = []

    for assignment in assignments:
        assignment_data.append(
            {
                "assignment": assignment,
                "submission": submission_map.get(
                    assignment.id
                ),
            }
        )

    return render(
        request,
        "assignments/course_assignments.html",
        {
            "course": course,
            "assignment_data": assignment_data,
            "is_teacher": is_teacher,
            "is_student": is_student,
        },
    )


@login_required
@require_POST
def delete_assignment(request, assignment_id):
    if request.user.role != "teacher":
        messages.error(
            request,
            "Sirf teacher assignment delete kar sakta hai.",
        )
        return redirect("student_dashboard")

    assignment = get_object_or_404(
        Assignment.objects.select_related("course"),
        id=assignment_id,
        course__teacher=request.user,
    )

    course_id = assignment.course_id
    assignment_title = assignment.title

    assignment.delete()

    messages.success(
        request,
        f"Assignment '{assignment_title}' delete ho gayi hai.",
    )

    return redirect(
        "course_assignments",
        course_id=course_id,
    )

@login_required
def student_assignments(request):
    if request.user.role != "student":
        return redirect("teacher_dashboard")

    student = get_object_or_404(
        StudentProfile,
        user=request.user,
    )

    # Sirf un courses ki assignments jin mein
    # logged-in student enrolled hai.
    enrolled_course_ids = (
        Enrollment.objects
        .filter(student=student)
        .values_list("course_id", flat=True)
    )

    student_submissions = (
        AssignmentSubmission.objects
        .filter(student=student)
    )

    assignments = (
        Assignment.objects
        .filter(course_id__in=enrolled_course_ids)
        .select_related(
            "course",
            "created_by",
        )
        .prefetch_related(
            Prefetch(
                "submissions",
                queryset=student_submissions,
                to_attr="current_student_submissions",
            )
        )
        .order_by(
            "due_date",
            "assignment_number",
        )
    )

    assignment_data = []

    for assignment in assignments:
        submission = (
            assignment.current_student_submissions[0]
            if assignment.current_student_submissions
            else None
        )

        assignment_data.append(
            {
                "assignment": assignment,
                "submission": submission,
            }
        )

    return render(
        request,
        "assignments/student_assignments.html",
        {
            "assignment_data": assignment_data,
            "student": student,
            "active_page": "assignments",
        },
    )

@login_required
def submit_assignment(request, assignment_id):
    """
    Student assignment ka topic dekhega aur apni
    completed assignment file upload karega.
    """

    if not _is_student(request.user):
        return redirect("teacher_dashboard")

    student = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    if student is None:
        messages.error(
            request,
            "Student profile nahi mili.",
        )
        return redirect("student_dashboard")

    assignment = get_object_or_404(
        Assignment.objects.select_related("course"),
        id=assignment_id,
    )

    is_enrolled = (
        Enrollment.objects
        .filter(
            student=student,
            course=assignment.course,
        )
        .exists()
    )

    if not is_enrolled:
        messages.error(
            request,
            "Aap is course mein enrolled nahi hain.",
        )
        return redirect("student_assignments")

    existing_submission = (
        AssignmentSubmission.objects
        .filter(
            assignment=assignment,
            student=student,
        )
        .first()
    )

    is_overdue = (
        assignment.due_date
        < timezone.localdate()
    )

    if request.method == "POST":
        if is_overdue and existing_submission is None:
            messages.error(
                request,
                "Assignment ki due date guzar chuki hai.",
            )
            return redirect(
                "submit_assignment",
                assignment_id=assignment.id,
            )

        if (
            existing_submission
            and not assignment.allow_resubmission
        ):
            messages.error(
                request,
                (
                    "Is assignment ke liye "
                    "re-submission allowed nahi hai."
                ),
            )
            return redirect(
                "submit_assignment",
                assignment_id=assignment.id,
            )

        submission_file = request.FILES.get(
            "submission_file"
        )

        if submission_file is None:
            messages.error(
                request,
                "Apni completed assignment file select karein.",
            )
            return redirect(
                "submit_assignment",
                assignment_id=assignment.id,
            )

        if submission_file.size > MAX_ASSIGNMENT_FILE_SIZE:
            messages.error(
                request,
                "File size 3 MB se zyada nahi ho sakti.",
            )
            return redirect(
                "submit_assignment",
                assignment_id=assignment.id,
            )

        if existing_submission:
            existing_submission.submission_file = (
                submission_file
            )
            existing_submission.status = "submitted"
            existing_submission.checked = False
            existing_submission.marks = None
            existing_submission.feedback = ""
            existing_submission.submitted_at = (
                timezone.now()
            )
            existing_submission.save()

            messages.success(
                request,
                "Assignment dobara submit ho gayi.",
            )
        else:
            AssignmentSubmission.objects.create(
                assignment=assignment,
                student=student,
                submission_file=submission_file,
                status="submitted",
            )

            messages.success(
                request,
                "Assignment successfully submit ho gayi.",
            )

        return redirect(
            "submit_assignment",
            assignment_id=assignment.id,
        )

    return render(
        request,
        "assignments/submit_assignment.html",
        {
            "assignment": assignment,
            "student": student,
            "existing_submission": existing_submission,
            "is_overdue": is_overdue,
        },
    )


@login_required
def review_submissions(request):
    """
    Teacher apne courses ki student submissions
    check karke marks aur feedback dega.
    """

    if not _is_teacher(request.user):
        return redirect("student_dashboard")

    submissions = (
        AssignmentSubmission.objects
        .filter(
            assignment__course__teacher=request.user,
        )
        .select_related(
            "assignment",
            "assignment__course",
            "student",
            "student__user",
        )
        .order_by("-submitted_at")
    )

    if request.method == "POST":
        submission_id = request.POST.get(
            "submission_id"
        )
        marks_value = request.POST.get(
            "marks",
            ""
        ).strip()
        feedback = request.POST.get(
            "feedback",
            ""
        ).strip()

        submission = get_object_or_404(
            AssignmentSubmission,
            id=submission_id,
            assignment__course__teacher=request.user,
        )

        try:
            marks = Decimal(marks_value)
        except (InvalidOperation, TypeError):
            messages.error(
                request,
                "Valid marks enter karein.",
            )
            return redirect("review_submissions")

        if marks < 0:
            messages.error(
                request,
                "Marks zero se kam nahi ho sakte.",
            )
            return redirect("review_submissions")

        if marks > submission.assignment.total_marks:
            messages.error(
                request,
                (
                    "Marks assignment ke total marks "
                    "se zyada nahi ho sakte."
                ),
            )
            return redirect("review_submissions")

        submission.marks = marks
        submission.feedback = feedback
        submission.checked = True
        submission.status = "checked"

        submission.save(
            update_fields=(
                "marks",
                "feedback",
                "checked",
                "status",
                "updated_at",
            )
        )

        messages.success(
            request,
            (
                f"{submission.student.student_id} "
                f"ki assignment check ho gayi."
            ),
        )

        return redirect("review_submissions")

    return render(
        request,
        "assignments/review_submissions.html",
        {
            "submissions": submissions,
        },
    )