from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render

from assignments.models import Assignment, AssignmentSubmission
from courses.models import Course, Enrollment
from notes.models import Note
from quizzes.models import Quiz
from teachers.models import TeacherProfile

from .decorators import student_required, teacher_required
from .forms import UserRegisterForm


def _role_dashboard(user):
    if not user or not user.is_authenticated:
        return None

    # Technical Django superuser
    if user.is_superuser:
        return "/admin/"

    role = getattr(user, "role", None)

    # Normal LMS administrator
    if role == "admin":
        return "admin_dashboard"

    if role == "teacher":
        return "teacher_dashboard"

    if role == "student":
        return "student_dashboard"

    return None


def register_view(request):
    if request.user.is_authenticated:
        destination = _role_dashboard(request.user)
        if destination:
            return redirect(destination)

    if request.method == "POST":
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            user = form.save()

            if user.role == "teacher":
                TeacherProfile.objects.get_or_create(user=user)

            login(request, user)
            return redirect(
                _role_dashboard(user) or "student_dashboard"
            )
    else:
        form = UserRegisterForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


def login_view(request):
    if request.user.is_authenticated:
        destination = _role_dashboard(
            request.user
        )

        if destination:
            return redirect(destination)

    error = None

    if request.method == "POST":
        username = request.POST.get(
            "username",
            "",
        ).strip()

        password = request.POST.get(
            "password",
            "",
        )

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is None:
            error = "Invalid username ya password."

        elif not user.is_active:
            error = "Yeh account inactive hai."

        else:
            destination = _role_dashboard(user)

            if destination is None:
                error = (
                    "Is account ko valid role assign "
                    "nahi kiya gaya."
                )
            else:
                login(request, user)
                return redirect(destination)

    return render(
        request,
        "accounts/login.html",
        {
            "error": error,
        },
    )

def logout_view(request):
    logout(request)
    return redirect("login")


@student_required
def student_dashboard(request):
    from dashboard.views import student_dashboard as portal_view
    return portal_view(request)


@teacher_required
def teacher_dashboard(request):
    teacher_profile = (
        TeacherProfile.objects
        .filter(user=request.user)
        .first()
    )

    teacher_courses = (
        Course.objects
        .filter(teacher=request.user)
        .order_by("code")
    )

    context = {
        "teacher": teacher_profile,
        "teacher_name": (
            request.user.first_name or request.user.username
        ),
        "teacher_courses": teacher_courses,
        "total_students": (
            Enrollment.objects
            .filter(course__teacher=request.user)
            .values("student_id")
            .distinct()
            .count()
        ),
        "assignments_created": (
            Assignment.objects
            .filter(course__teacher=request.user)
            .count()
        ),
        "pending_submissions": (
            AssignmentSubmission.objects
            .filter(
                assignment__course__teacher=request.user,
                checked=False,
            )
            .count()
        ),
        "notes_uploaded": (
            Note.objects
            .filter(course__teacher=request.user)
            .count()
        ),
        "quizzes_created": (
            Quiz.objects
            .filter(teacher=request.user)
            .count()
        ),
        "recent_submissions": (
            AssignmentSubmission.objects
            .filter(assignment__course__teacher=request.user)
            .select_related(
                "assignment",
                "student",
                "student__user",
            )
            .order_by("-submitted_at")[:5]
        ),
    }

    return render(
        request,
        "dashboard/teacher_dashboard.html",
        context,
    )


def admin_dashboard(request):
    """Delegate the public admin URL to the central admin portal."""
    from dashboard.views import admin_dashboard as portal_view
    return portal_view(request)


@teacher_required
def teacher_my_courses(request):
    teacher_courses = (
        Course.objects
        .filter(teacher=request.user)
        .order_by("code")
    )

    course_data = []

    for course in teacher_courses:
        course_data.append({
            "course": course,
            "students_count": course.enrollments.count(),
            "assignments_count": (
                Assignment.objects.filter(course=course).count()
            ),
            "notes_count": Note.objects.filter(course=course).count(),
        })

    return render(
        request,
        "accounts/teacher_my_courses.html",
        {"course_data": course_data},
    )