from django.contrib import messages
from django.contrib.auth.decorators import (
    login_required,
)
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)

from assignments.models import Assignment
from attendance.models import AttendanceRecord
from fees.models import FeeVoucher
from institutions.services import (
    scope_queryset_by_institution,
)
from notes.models import Note
from quizzes.models import Quiz
from results.models import Result
from students.models import StudentProfile

from .models import Course, Enrollment


# ============================================================
# Common helpers
# ============================================================

def get_available_courses(user):
    """
    Return only courses belonging to the logged-in user's
    institution. Technical superuser can access all courses.
    """

    return scope_queryset_by_institution(
        Course.objects.select_related(
            "institution",
            "teacher",
        ),
        user,
        institution_lookup="institution",
    )


def get_student_profile(user):
    """
    Return the student's profile only when it belongs to
    the logged-in user and the same institution.
    """

    queryset = (
        StudentProfile.objects
        .select_related(
            "user",
            "user__institution",
        )
        .filter(user=user)
    )

    queryset = scope_queryset_by_institution(
        queryset,
        user,
        institution_lookup="user__institution",
    )

    return queryset.first()


def is_teacher(user):
    """
    Only actual teachers and technical superusers can access
    teacher class workspaces.

    is_staff alone does not provide teacher access because an
    institution admin must not automatically become a teacher.
    """

    return (
        user.is_authenticated
        and (
            getattr(user, "role", None) == "teacher"
            or user.is_superuser
        )
    )


# ============================================================
# Student My Courses
# ============================================================

@login_required
def my_courses(request):
    student_profile = get_student_profile(
        request.user
    )

    if student_profile:
        enrollments = (
            Enrollment.objects
            .filter(
                student=student_profile,
            )
            .select_related(
                "student",
                "student__user",
                "course",
                "course__institution",
                "course__teacher",
            )
        )

        enrollments = (
            scope_queryset_by_institution(
                enrollments,
                request.user,
                institution_lookup="course__institution",
            )
            .order_by(
                "course__semester",
                "course__code",
            )
        )
    else:
        enrollments = Enrollment.objects.none()

    return render(
        request,
        "courses/my_courses.html",
        {
            "active_page": "courses",
            "student_profile": student_profile,
            "enrollments": enrollments,
        },
    )

# ============================================================
# Course List
# ============================================================

@login_required
def course_list(request):
    courses = (
        get_available_courses(request.user)
        .order_by(
            "semester",
            "code",
        )
    )

    return render(
        request,
        "courses/course_list.html",
        {
            "courses": courses,
        },
    )


# ============================================================
# Course Detail
# ============================================================

@login_required
def course_detail(request, course_id):
    course = get_object_or_404(
        get_available_courses(request.user),
        id=course_id,
    )

    student_profile = get_student_profile(
        request.user
    )

    is_enrolled = False

    if student_profile:
        is_enrolled = (
            Enrollment.objects
            .filter(
                student=student_profile,
                course=course,
            )
            .exists()
        )

    return render(
        request,
        "courses/course_detail.html",
        {
            "course": course,
            "is_enrolled": is_enrolled,
            "student_profile": student_profile,
        },
    )


# ============================================================
# Course Enrollment
# ============================================================

@login_required
def enroll_course(request, course_id):
    if getattr(request.user, "role", None) != "student":
        messages.error(
            request,
            "Only students can enroll in courses.",
        )

        return redirect("course_list")

    course = get_object_or_404(
        get_available_courses(request.user),
        id=course_id,
    )

    student_profile = get_student_profile(
        request.user
    )

    if not student_profile:
        messages.error(
            request,
            "Student profile not found.",
        )

        return redirect("student_dashboard")

    # Additional explicit protection against cross-institution
    # enrollment.
    if (
        student_profile.user.institution_id
        != course.institution_id
    ):
        messages.error(
            request,
            (
                "You cannot enroll in another "
                "institution's course."
            ),
        )

        return redirect("course_list")

    try:
        course_semester = int(
            course.semester
        )
    except (TypeError, ValueError):
        messages.error(
            request,
            "Invalid course semester.",
        )

        return redirect(
            "course_detail",
            course_id=course.id,
        )

    voucher = (
        FeeVoucher.objects
        .filter(
            student=student_profile,
            student__user__institution=(
                request.user.institution
            ),
            semester=course_semester,
        )
        .order_by(
            "-created_at",
        )
        .first()
    )

    if not voucher:
        messages.error(
            request,
            (
                "Fee voucher is not available for this "
                "semester. Please contact administration."
            ),
        )

        return redirect("fee_voucher")

    if voucher.status != "Paid":
        messages.error(
            request,
            (
                "Please pay your semester fee before "
                "enrolling in this course."
            ),
        )

        return redirect("fee_voucher")

    enrollment, created = (
        Enrollment.objects.get_or_create(
            student=student_profile,
            course=course,
        )
    )

    if created:
        messages.success(
            request,
            (
                f"You have successfully enrolled in "
                f"{course.code} - {course.title}."
            ),
        )
    else:
        messages.info(
            request,
            "You are already enrolled in this course.",
        )

    return redirect(
        "course_detail",
        course_id=course.id,
    )


# ============================================================
# Teacher Class Workspace
# ============================================================

@login_required
def teacher_class_workspace(
    request,
    course_id,
):
    if not is_teacher(request.user):
        messages.error(
            request,
            (
                "Only teachers can access "
                "class workspaces."
            ),
        )

        if getattr(
            request.user,
            "role",
            None,
        ) == "admin":
            return redirect("admin_dashboard")

        return redirect("student_dashboard")

    available_courses = get_available_courses(
        request.user
    )

    if request.user.is_superuser:
        course = get_object_or_404(
            available_courses,
            id=course_id,
        )
    else:
        course = get_object_or_404(
            available_courses,
            id=course_id,
            teacher=request.user,
        )

    enrollments = (
        Enrollment.objects
        .filter(
            course=course,
            student__user__institution=(
                course.institution
            ),
        )
        .select_related(
            "student",
            "student__user",
            "student__user__institution",
        )
        .order_by(
            "student__student_id",
        )
    )

    # ========================================================
    # Recent course content
    # ========================================================

    recent_notes = (
        Note.objects
        .filter(course=course)
        .order_by("-id")[:5]
    )

    recent_quizzes = (
        Quiz.objects
        .filter(course=course)
        .order_by("-id")[:5]
    )

    recent_assignments = (
        Assignment.objects
        .filter(course=course)
        .order_by("-id")[:5]
    )

    # ========================================================
    # Attendance analytics
    # ========================================================

    attendance_records = (
        AttendanceRecord.objects
        .filter(
            session__course=course,
        )
    )

    total_attendance_records = (
        attendance_records.count()
    )

    present_records = (
        attendance_records
        .filter(
            status__iexact="present",
        )
        .count()
    )

    if total_attendance_records > 0:
        attendance_average = round(
            (
                present_records
                / total_attendance_records
            )
            * 100,
            2,
        )
    else:
        attendance_average = 0

    # ========================================================
    # Result analytics
    # ========================================================

    results = (
        Result.objects
        .filter(
            course=course,
            published=True,
            student__user__institution=(
                course.institution
            ),
        )
        .select_related(
            "student",
            "student__user",
        )
    )

    published_results_count = results.count()

    if published_results_count > 0:
        total_result_percentage = sum(
            float(result.percentage)
            for result in results
        )

        average_result = round(
            (
                total_result_percentage
                / published_results_count
            ),
            2,
        )
    else:
        average_result = 0

    # ========================================================
    # Student progress
    # ========================================================

    progress_data = []

    results_by_student = {
        result.student_id: result
        for result in results
    }

    for enrollment in enrollments:
        student = enrollment.student

        progress_data.append(
            {
                "student": student,
                "result": (
                    results_by_student.get(
                        student.id
                    )
                ),
            }
        )

    context = {
        "course": course,
        "enrollments": enrollments,
        "total_students": enrollments.count(),
        "recent_notes": recent_notes,
        "recent_quizzes": recent_quizzes,
        "recent_assignments": (
            recent_assignments
        ),
        "attendance_average": (
            attendance_average
        ),
        "average_marks": average_result,
        "published_results_count": (
            published_results_count
        ),
        "progress_data": progress_data,
    }

    return render(
        request,
        "courses/teacher_class_workspace.html",
        context,
    )