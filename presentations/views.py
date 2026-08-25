from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)

from courses.models import (
    Course,
    Enrollment,
)
from students.models import StudentProfile

from .forms import (
    PresentationForm,
    PresentationReviewForm,
    PresentationSubmissionForm,
)
from .models import (
    Presentation,
    PresentationSubmission,
)


# ============================================================
# Role helpers
# ============================================================

def is_teacher(user):
    return (
        getattr(user, "role", None) == "teacher"
        or user.is_staff
        or user.is_superuser
    )


def is_student(user):
    return getattr(user, "role", None) == "student"


def get_student_profile(user):
    return (
        StudentProfile.objects
        .filter(user=user)
        .first()
    )


# ============================================================
# Teacher: Presentation List
# ============================================================

@login_required
def presentation_list(request, course_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can access this page.",
        )
        return redirect("student_dashboard")

    course = get_object_or_404(
        Course,
        id=course_id,
        teacher=request.user,
    )

    presentations = (
        Presentation.objects
        .filter(
            course=course,
            teacher=request.user,
        )
        .select_related(
            "course",
            "teacher",
        )
        .prefetch_related("submissions")
        .order_by("-created_at")
    )

    return render(
        request,
        "presentations/presentation_list.html",
        {
            "course": course,
            "presentations": presentations,
        },
    )


# ============================================================
# Teacher: Create Presentation
# ============================================================

@login_required
def create_presentation(request, course_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can create presentations.",
        )
        return redirect("student_dashboard")

    course = get_object_or_404(
        Course,
        id=course_id,
        teacher=request.user,
    )

    if request.method == "POST":
        form = PresentationForm(request.POST)

        if form.is_valid():
            presentation = form.save(commit=False)
            presentation.course = course
            presentation.teacher = request.user
            presentation.save()

            messages.success(
                request,
                (
                    f'Presentation "{presentation.title}" '
                    "created successfully."
                ),
            )

            return redirect(
                "presentation_list",
                course_id=course.id,
            )
    else:
        form = PresentationForm()

    return render(
        request,
        "presentations/presentation_form.html",
        {
            "course": course,
            "form": form,
            "page_title": "Create Presentation Topic",
        },
    )


# ============================================================
# Teacher: Edit Presentation
# ============================================================

@login_required
def edit_presentation(request, presentation_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can edit presentations.",
        )
        return redirect("student_dashboard")

    presentation = get_object_or_404(
        Presentation.objects.select_related(
            "course",
        ),
        id=presentation_id,
        teacher=request.user,
    )

    if request.method == "POST":
        form = PresentationForm(
            request.POST,
            instance=presentation,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Presentation updated successfully.",
            )

            return redirect(
                "presentation_list",
                course_id=presentation.course_id,
            )
    else:
        form = PresentationForm(
            instance=presentation,
        )

    return render(
        request,
        "presentations/presentation_form.html",
        {
            "course": presentation.course,
            "form": form,
            "page_title": "Edit Presentation Topic",
        },
    )


# ============================================================
# Teacher: Delete Presentation
# ============================================================

@login_required
def delete_presentation(request, presentation_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can delete presentations.",
        )
        return redirect("student_dashboard")

    presentation = get_object_or_404(
        Presentation,
        id=presentation_id,
        teacher=request.user,
    )

    course_id = presentation.course_id

    if request.method == "POST":
        title = presentation.title
        presentation.delete()

        messages.success(
            request,
            f'Presentation "{title}" deleted successfully.',
        )

    return redirect(
        "presentation_list",
        course_id=course_id,
    )


# ============================================================
# Student: Published presentations
# ============================================================

@login_required
def student_presentations(request):
    if not is_student(request.user):
        messages.error(
            request,
            "Only students can access presentations.",
        )

        if is_teacher(request.user):
            return redirect("teacher_dashboard")

        return redirect("login")

    student_profile = get_student_profile(
        request.user,
    )

    if student_profile is None:
        messages.error(
            request,
            "Student profile not found.",
        )
        return redirect("student_dashboard")

    # Shoaib ke enrolled course IDs:
    # CS301=3, AI401=10, DS301=8
    enrolled_course_ids = list(
        Enrollment.objects
        .filter(student=student_profile)
        .values_list(
            "course_id",
            flat=True,
        )
        .distinct()
    )

    selected_course_id = request.GET.get(
        "course",
        "",
    ).strip()

    presentations_query = (
        Presentation.objects
        .filter(
            course_id__in=enrolled_course_ids,
            status="published",
        )
        .select_related(
            "course",
            "teacher",
        )
    )

    if selected_course_id:
        try:
            selected_course_id = int(
                selected_course_id
            )
        except (TypeError, ValueError):
            selected_course_id = None

        if selected_course_id is not None:
            # Selected course student ka enrolled course
            # hona zaroori hai.
            if selected_course_id in enrolled_course_ids:
                presentations_query = (
                    presentations_query.filter(
                        course_id=selected_course_id,
                    )
                )
            else:
                presentations_query = (
                    presentations_query.none()
                )

    presentations = list(
        presentations_query.order_by(
            "due_date",
            "-created_at",
        )
    )

    presentation_ids = [
        presentation.id
        for presentation in presentations
    ]

    submissions = (
        PresentationSubmission.objects
        .filter(
            student=request.user,
            presentation_id__in=presentation_ids,
        )
        .select_related(
            "presentation",
        )
    )

    submissions_by_presentation = {
        submission.presentation_id: submission
        for submission in submissions
    }

    presentation_data = [
        {
            "presentation": presentation,
            "submission": (
                submissions_by_presentation.get(
                    presentation.id
                )
            ),
        }
        for presentation in presentations
    ]

    selected_course = None

    if selected_course_id:
        selected_course = (
            Course.objects
            .filter(
                id=selected_course_id,
                id__in=enrolled_course_ids,
            )
            .first()
        )

    return render(
        request,
        "presentations/student_presentations.html",
        {
            # Template ke liye main context.
            "presentation_data": presentation_data,

            # Compatibility ke liye direct records bhi.
            "presentations": presentations,

            "presentations_count": len(
                presentation_data
            ),
            "selected_course_id": selected_course_id,
            "selected_course": selected_course,
            "enrolled_course_ids": enrolled_course_ids,
            "active_page": "presentations",
        },
    )


# ============================================================
# Student: Submit or update presentation
# ============================================================

@login_required
def submit_presentation(request, presentation_id):
    if not is_student(request.user):
        messages.error(
            request,
            "Only students can submit presentations.",
        )

        if is_teacher(request.user):
            return redirect("teacher_dashboard")

        return redirect("login")

    student_profile = get_student_profile(
        request.user,
    )

    if student_profile is None:
        messages.error(
            request,
            "Student profile not found.",
        )
        return redirect("student_dashboard")

    presentation = get_object_or_404(
        Presentation.objects.select_related(
            "course",
            "teacher",
        ),
        id=presentation_id,
        status="published",
    )

    enrollment_exists = (
        Enrollment.objects
        .filter(
            student=student_profile,
            course=presentation.course,
        )
        .exists()
    )

    if not enrollment_exists:
        messages.error(
            request,
            "You are not enrolled in this course.",
        )
        return redirect("student_presentations")

    submission = (
        PresentationSubmission.objects
        .filter(
            presentation=presentation,
            student=request.user,
        )
        .first()
    )

    if (
        presentation.is_expired
        and not presentation.allow_late_submission
    ):
        messages.error(
            request,
            (
                "Submission deadline has passed and "
                "late submission is not allowed."
            ),
        )

        return redirect(
            (
                "/presentations/student/"
                f"?course={presentation.course_id}"
            )
        )

    if request.method == "POST":
        form = PresentationSubmissionForm(
            request.POST,
            request.FILES,
            instance=submission,
        )

        if form.is_valid():
            saved_submission = form.save(
                commit=False,
            )

            saved_submission.presentation = (
                presentation
            )
            saved_submission.student = request.user

            if submission is not None:
                saved_submission.marks = None
                saved_submission.remarks = ""

            saved_submission.save()

            if submission is None:
                success_message = (
                    "Presentation submitted successfully."
                )
            else:
                success_message = (
                    "Presentation submission updated "
                    "successfully."
                )

            messages.success(
                request,
                success_message,
            )

            return redirect(
                (
                    "/presentations/student/"
                    f"?course={presentation.course_id}"
                )
            )
    else:
        form = PresentationSubmissionForm(
            instance=submission,
        )

    return render(
        request,
        "presentations/submit_presentations.html",
        {
            "presentation": presentation,
            "form": form,
            "submission": submission,
            "active_page": "presentations",
        },
    )


# ============================================================
# Teacher: View submissions
# ============================================================

@login_required
def presentation_submissions(
    request,
    presentation_id,
):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can review submissions.",
        )
        return redirect("student_dashboard")

    presentation = get_object_or_404(
        Presentation.objects.select_related(
            "course",
            "teacher",
        ),
        id=presentation_id,
        teacher=request.user,
    )

    submissions = (
        PresentationSubmission.objects
        .filter(
            presentation=presentation,
        )
        .select_related(
            "student",
        )
        .order_by(
            "student__username",
        )
    )

    return render(
        request,
        "presentations/presentation_submissions.html",
        {
            "presentation": presentation,
            "course": presentation.course,
            "submissions": submissions,
        },
    )


# ============================================================
# Teacher: Review submission
# ============================================================

@login_required
def review_presentation_submission(
    request,
    submission_id,
):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can review submissions.",
        )
        return redirect("student_dashboard")

    submission = get_object_or_404(
        PresentationSubmission.objects.select_related(
            "presentation",
            "presentation__course",
            "presentation__teacher",
            "student",
        ),
        id=submission_id,
        presentation__teacher=request.user,
    )

    presentation = submission.presentation

    if request.method == "POST":
        form = PresentationReviewForm(
            request.POST,
            instance=submission,
            presentation=presentation,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                (
                    "Marks and remarks saved for "
                    f"{submission.student.username}."
                ),
            )

            return redirect(
                "presentation_submissions",
                presentation_id=presentation.id,
            )
    else:
        form = PresentationReviewForm(
            instance=submission,
            presentation=presentation,
        )

    return render(
        request,
        "presentations/review_submission.html",
        {
            "submission": submission,
            "presentation": presentation,
            "course": presentation.course,
            "form": form,
        },
    )