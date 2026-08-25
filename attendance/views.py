from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone
import uuid
from urllib.parse import unquote

from django.contrib.auth.decorators import (
    login_required,
    user_passes_test,
)
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from courses.models import Course, Enrollment
from students.models import (
    StudentIdentityCard,
    StudentProfile,
)
from .models import (
    AttendanceRecord,
    AttendanceSession,
    GateAttendance,

)


# ============================================================
# Teacher: Take Attendance
# ============================================================

@login_required
def take_attendance(request):
    if getattr(request.user, "role", None) != "teacher":
        return redirect("student_dashboard")

    teacher_courses = (
        Course.objects
        .filter(teacher=request.user)
        .order_by("semester", "code")
    )

    selected_course = None
    students = []

    course_id = (
        request.POST.get("course_id")
        or request.GET.get("course_id")
    )

    if course_id:
        selected_course = get_object_or_404(
            Course,
            id=course_id,
            teacher=request.user,
        )

        student_ids = (
            Enrollment.objects
            .filter(course=selected_course)
            .values_list("student_id", flat=True)
        )

        students = (
            StudentProfile.objects
            .filter(id__in=student_ids)
            .select_related("user")
            .order_by("student_id")
        )

    if request.method == "POST":
        if not selected_course:
            messages.error(
                request,
                "Please select a valid course.",
            )
            return redirect("take_attendance")

        lecture_number = request.POST.get(
            "lecture_number"
        )

        try:
            lecture_number = int(lecture_number)
        except (TypeError, ValueError):
            messages.error(
                request,
                "Lecture number must be numeric.",
            )
            return redirect(
                f"/attendance/take/"
                f"?course_id={selected_course.id}"
            )

        total_lectures = selected_course.total_lectures

        if (
            lecture_number < 1
            or lecture_number > total_lectures
        ):
            messages.error(
                request,
                (
                    "Lecture number must be between "
                    f"1 and {total_lectures}."
                ),
            )
            return redirect(
                f"/attendance/take/"
                f"?course_id={selected_course.id}"
            )

        session, created = (
            AttendanceSession.objects.get_or_create(
                course=selected_course,
                lecture_number=lecture_number,
                defaults={
                    "teacher": request.user,
                    "date": timezone.localdate(),
                },
            )
        )

        if not created:
            session.teacher = request.user
            session.date = timezone.localdate()
            session.save(
                update_fields=(
                    "teacher",
                    "date",
                )
            )

        for student in students:
            status = request.POST.get(
                f"status_{student.id}",
                "absent",
            )

            if status not in {
                "present",
                "absent",
            }:
                status = "absent"

            AttendanceRecord.objects.update_or_create(
                session=session,
                student=student,
                defaults={
                    "status": status,
                },
            )

        messages.success(
            request,
            (
                "Attendance saved for Lecture "
                f"{lecture_number}."
            ),
        )

        return redirect(
            f"/attendance/take/"
            f"?course_id={selected_course.id}"
        )

    return render(
        request,
        "attendance/take_attendance.html",
        {
            "teacher_courses": teacher_courses,
            "selected_course": selected_course,
            "students": students,
        },
    )


# ============================================================
# Student: View Attendance
# ============================================================

@login_required
def student_attendance(request):
    if getattr(request.user, "role", None) != "student":
        return redirect("teacher_dashboard")

    student = (
        StudentProfile.objects
        .filter(user=request.user)
        .first()
    )

    if not student:
        messages.error(
            request,
            "Student profile not found.",
        )
        return redirect("student_dashboard")

    enrollments = (
        Enrollment.objects
        .filter(student=student)
        .select_related("course")
    )

    attendance_data = []

    for enrollment in enrollments:
        course = enrollment.course
        total_lectures = course.total_lectures

        records = AttendanceRecord.objects.filter(
            student=student,
            session__course=course,
        )

        marked_lectures = records.count()

        attended_lectures = records.filter(
            status="present"
        ).count()

        absent_lectures = records.filter(
            status="absent"
        ).count()

        percentage = (
            round(
                (
                    attended_lectures
                    / marked_lectures
                ) * 100,
                2,
            )
            if marked_lectures
            else 0
        )

        attendance_data.append(
            {
                "course": course,
                "total_lectures": total_lectures,
                "marked_lectures": marked_lectures,
                "attended_lectures": attended_lectures,
                "absent_lectures": absent_lectures,
                "percentage": percentage,
                "status": (
                    "Eligible"
                    if percentage >= 75
                    else "Short Attendance"
                ),
            }
        )

    return render(
        request,
        "attendance/student_attendance.html",
        {
            "student": student,
            "attendance_data": attendance_data,
        },
    )


# ============================================================
# Admin: Institution Attendance Reports
# ============================================================

@login_required
def admin_attendance_reports(request):
    role = getattr(request.user, "role", None)

    if not (
        request.user.is_superuser
        or role == "admin"
    ):
        messages.error(
            request,
            "You are not allowed to view this report.",
        )

        if role == "teacher":
            return redirect("teacher_dashboard")

        return redirect("student_dashboard")

    selected_course_id = request.GET.get(
        "course",
        "",
    ).strip()

    selected_date = request.GET.get(
        "date",
        "",
    ).strip()

    courses = Course.objects.all().order_by(
        "code",
        "title",
    )

    records = (
        AttendanceRecord.objects
        .select_related(
            "session",
            "session__course",
            "session__teacher",
            "student",
            "student__user",
        )
        .order_by(
            "-session__date",
            "session__course__code",
            "student__student_id",
        )
    )

    sessions = (
        AttendanceSession.objects
        .select_related(
            "course",
            "teacher",
        )
        .annotate(
            total_students=Count(
                "records",
                distinct=True,
            ),
            present_students=Count(
                "records",
                filter=Q(
                    records__status="present"
                ),
                distinct=True,
            ),
            absent_students=Count(
                "records",
                filter=Q(
                    records__status="absent"
                ),
                distinct=True,
            ),
        )
        .order_by(
            "-date",
            "-id",
        )
    )

    if selected_course_id:
        records = records.filter(
            session__course_id=selected_course_id
        )

        sessions = sessions.filter(
            course_id=selected_course_id
        )

    if selected_date:
        records = records.filter(
            session__date=selected_date
        )

        sessions = sessions.filter(
            date=selected_date
        )

    total_records = records.count()

    present_records = records.filter(
        status="present"
    ).count()

    absent_records = records.filter(
        status="absent"
    ).count()

    overall_percentage = (
        round(
            (present_records / total_records) * 100,
            2,
        )
        if total_records
        else 0
    )

    course_rows = (
        records
        .values(
            "session__course_id",
            "session__course__code",
            "session__course__title",
        )
        .annotate(
            marked_count=Count("id"),
            present_count=Count(
                "id",
                filter=Q(status="present"),
            ),
            absent_count=Count(
                "id",
                filter=Q(status="absent"),
            ),
            student_count=Count(
                "student_id",
                distinct=True,
            ),
            session_count=Count(
                "session_id",
                distinct=True,
            ),
        )
        .order_by(
            "session__course__code"
        )
    )

    course_reports = []

    for row in course_rows:
        marked_count = row["marked_count"]
        present_count = row["present_count"]

        percentage = (
            round(
                (present_count / marked_count) * 100,
                2,
            )
            if marked_count
            else 0
        )

        course_reports.append(
            {
                **row,
                "percentage": percentage,
            }
        )

    session_reports = []

    for session in sessions[:50]:
        percentage = (
            round(
                (
                    session.present_students
                    / session.total_students
                ) * 100,
                2,
            )
            if session.total_students
            else 0
        )

        student_records = (
            AttendanceRecord.objects
            .filter(session=session)
            .select_related(
                "student",
                "student__user",
            )
            .order_by("student__student_id")
        )

        students = []

        for attendance_record in student_records:
            student_user = attendance_record.student.user

            student_name = (
                student_user.get_full_name().strip()
                or student_user.username
            )

            students.append(
                {
                    "name": student_name,
                    "student_id": (
                        attendance_record.student.student_id
                    ),
                    "status": attendance_record.status,
                }
            )

        session_reports.append(
            {
                "session": session,
                "percentage": percentage,
                "students": students,
            }
        )

    context = {
        "active_page": "attendance_reports",
        "admin_name": (
            request.user.first_name
            or request.user.username
        ),
        "courses": courses,
        "selected_course_id": selected_course_id,
        "selected_date": selected_date,
        "total_records": total_records,
        "present_records": present_records,
        "absent_records": absent_records,
        "overall_percentage": overall_percentage,
        "course_reports": course_reports,
        "session_reports": session_reports,
    }

    return render(
        request,
        "attendance/admin_attendance_reports.html",
        context,
    )

# ============================================================
# Gate Attendance: QR Scanner
# ============================================================

def _gate_staff_user(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or getattr(user, "role", None) == "admin"
    )


def _card_queryset_for_gate_user(user):
    cards = (
        StudentIdentityCard.objects
        .select_related(
            "student",
            "student__user",
            "student__user__institution",
        )
    )

    if user.is_superuser:
        return cards

    if getattr(user, "institution_id", None):
        return cards.filter(
            student__user__institution_id=user.institution_id,
        )

    return cards.none()


def _extract_verification_token(scanned_value):
    """
    Scanner raw UUID ya full verification URL dono bhej sakta hai.
    """

    cleaned_value = unquote(
        str(scanned_value or "").strip()
    ).rstrip("/")

    if not cleaned_value:
        return None

    token_value = cleaned_value.split("/")[-1]

    try:
        return uuid.UUID(token_value)
    except (
        ValueError,
        TypeError,
        AttributeError,
    ):
        return None


@login_required
@user_passes_test(_gate_staff_user)
def gate_attendance_scanner(request):
    """
    Gate staff ke liye live scanner page.
    QR scanner keyboard ki tarah token / URL field mein bhejega.
    """

    return render(
        request,
        "attendance/gate_attendance_scanner.html",
        {
            "active_page": "gate_attendance",
            "default_gate_name": "Main Gate",
        },
    )


@login_required
@user_passes_test(_gate_staff_user)
@require_POST
def gate_attendance_scan_api(request):
    """
    QR token verify karta hai aur valid active card par
    daily gate attendance create/update karta hai.
    """

    scanned_value = request.POST.get(
        "scanned_value",
        "",
    )

    gate_name = request.POST.get(
        "gate_name",
        "Main Gate",
    ).strip()

    if not gate_name:
        gate_name = "Main Gate"

    token = _extract_verification_token(
        scanned_value,
    )

    if not token:
        return JsonResponse(
            {
                "success": False,
                "status": "invalid_qr",
                "message": (
                    "QR code valid identity-card "
                    "verification token nahi hai."
                ),
            },
            status=400,
        )

    card = (
        _card_queryset_for_gate_user(request.user)
        .filter(
            verification_token=token,
        )
        .first()
    )

    if not card:
        return JsonResponse(
            {
                "success": False,
                "status": "card_not_found",
                "message": (
                    "Identity card nahi mila ya "
                    "yeh aapki institution ka card nahi hai."
                ),
            },
            status=404,
        )

    today = timezone.localdate()
    now = timezone.now()

    if not card.is_active:
        return JsonResponse(
            {
                "success": False,
                "status": "card_inactive",
                "message": (
                    "Entry denied: Student identity "
                    "card inactive hai."
                ),
                "student": {
                    "name": card.student.display_name,
                    "student_id": card.student.student_id,
                },
            },
            status=403,
        )

    if (
        card.expires_at
        and card.expires_at < today
    ):
        return JsonResponse(
            {
                "success": False,
                "status": "card_expired",
                "message": (
                    "Entry denied: Student identity "
                    "card expire ho chuka hai."
                ),
                "student": {
                    "name": card.student.display_name,
                    "student_id": card.student.student_id,
                },
            },
            status=403,
        )

    with transaction.atomic():
        attendance, created = (
            GateAttendance.objects
            .select_for_update()
            .get_or_create(
                student=card.student,
                attendance_date=today,
                defaults={
                    "identity_card": card,
                    "institution": card.institution,
                    "first_scanned_at": now,
                    "last_scanned_at": now,
                    "scan_count": 1,
                    "gate_name": gate_name,
                    "scanned_by": request.user,
                },
            )
        )

        if not created:
            attendance.identity_card = card
            attendance.last_scanned_at = now
            attendance.scan_count += 1
            attendance.gate_name = gate_name
            attendance.scanned_by = request.user

            attendance.save(
                update_fields=(
                    "identity_card",
                    "last_scanned_at",
                    "scan_count",
                    "gate_name",
                    "scanned_by",
                    "updated_at",
                ),
            )

    student_user = card.student.user
    photo_url = ""

    if student_user.profile_picture:
        photo_url = request.build_absolute_uri(
            student_user.profile_picture.url,
        )

    message = (
        "Entry allowed. Attendance mark ho gayi."
        if created
        else (
            "Entry allowed. Aaj ki attendance "
            "already marked thi; scan time update ho gaya."
        )
    )

    return JsonResponse(
        {
            "success": True,
            "status": "entry_allowed",
            "message": message,
            "created": created,
            "attendance": {
                "date": str(attendance.attendance_date),
                "first_scanned_at": (
                    attendance.first_scanned_at.strftime(
                        "%d %b %Y, %I:%M %p",
                    )
                ),
                "last_scanned_at": (
                    attendance.last_scanned_at.strftime(
                        "%d %b %Y, %I:%M %p",
                    )
                ),
                "scan_count": attendance.scan_count,
                "gate_name": attendance.gate_name,
            },
            "student": {
                "name": card.student.display_name,
                "student_id": card.student.student_id,
                "department": (
                    card.student.display_academic_field
                ),
                "level": card.student.display_level,
                "photo_url": photo_url,
            },
            "institution": {
                "name": card.institution.name,
                "type": (
                    card.institution
                    .get_institution_type_display()
                ),
            },
        },
    )


@login_required
@user_passes_test(_gate_staff_user)
def gate_attendance_records(request):
    """
    Aaj ya selected date ki gate attendance report.
    """

    selected_date = request.GET.get(
        "date",
        "",
    ).strip()

    records = (
        GateAttendance.objects
        .select_related(
            "student",
            "student__user",
            "institution",
            "identity_card",
            "scanned_by",
        )
        .order_by(
            "-last_scanned_at",
        )
    )

    if not request.user.is_superuser:
        records = records.filter(
            institution_id=request.user.institution_id,
        )

    if selected_date:
        records = records.filter(
            attendance_date=selected_date,
        )
    else:
        selected_date = str(
            timezone.localdate(),
        )

        records = records.filter(
            attendance_date=selected_date,
        )

    return render(
        request,
        "attendance/gate_attendance_records.html",
        {
            "active_page": "gate_attendance",
            "records": records,
            "selected_date": selected_date,
            "total_records": records.count(),
        },
    )