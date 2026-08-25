import csv
from datetime import date, time
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper

from accounts.decorators import admin_required
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from courses.models import Course, Enrollment
from institutions.models import Institution
from notifications.models import Notification
from students.models import StudentProfile

from .models import (
    Exam,
    ExamAttendance,
    ExamAuditLog,
    ExamMark,
    ExamSubject,
    ExamRollNumberSlip,
    RecheckingRequest,
    GradePolicy,
    GradeRule,
)


def _parse_date(value):
    return date.fromisoformat(value)


def _parse_time(value):
    return time.fromisoformat(value)


def _parse_marks(value):
    """Empty input ko zero aur entered value ko Decimal banata hai."""
    value = (value or "0").strip()
    return Decimal(value)


def _send_exam_notification(user, title, message, link):
    """In-app notification create karta aur configured email par message bhejta hai."""
    Notification.objects.create(
        user=user,
        notification_type="result",
        title=title,
        message=message,
        link=link,
    )

    if user.email:
        send_mail(
            subject=f"AI LMS: {title}",
            message=message,
            from_email=None,
            recipient_list=[user.email],
            fail_silently=True,
        )


def _write_exam_audit(actor, action, subject, details=None):
    """Exam workflow ka ek permanent audit event save karta hai."""

    ExamAuditLog.objects.create(
        exam=subject.exam,
        exam_subject=subject,
        actor=actor,
        action=action,
        details=details or {},
    )


def _refresh_exam_status(exam):
    """Subject workflow ko dekh kar parent exam ka status update karta hai."""
    subjects = exam.subjects.all()

    if not subjects.exists():
        exam.status = "draft"
    elif subjects.filter(marks_locked=False).exists():
        exam.status = "marks_entry"
    elif subjects.filter(marks_approved=False).exists():
        exam.status = "review"
    elif subjects.filter(results_published=False).exists():
        exam.status = "review"
    else:
        exam.status = "published"

    exam.save(update_fields=("status", "updated_at"))


@admin_required
def exam_setup(request):
    institutions = Institution.objects.order_by("name")
    grade_policies = (
        GradePolicy.objects
        .filter(
            is_active=True,
        )
        .select_related(
            "institution",
        )
        .order_by(
            "institution__name",
            "department",
            "name",
        )
    )
    if request.method == "POST":
        try:
            exam = Exam(
                institution_id=request.POST.get("institution"),
                grade_policy_id=(
                    int(request.POST["grade_policy"])
                    if request.POST.get("grade_policy")
                    else None
                ),
                title=request.POST.get("title", "").strip(),
                exam_type=request.POST.get("exam_type", ""),
                academic_session=request.POST.get(
                    "academic_session",
                    "",
                ).strip(),
                semester=(
                    int(request.POST["semester"])
                    if request.POST.get("semester")
                    else None
                ),
                start_date=_parse_date(request.POST.get("start_date", "")),
                end_date=_parse_date(request.POST.get("end_date", "")),
                created_by=request.user,
            )

            exam.full_clean()
            exam.save()

        except (
            ValueError,
            TypeError,
            ValidationError,
        ) as error:
            messages.error(
                request,
                f"Exam save nahi hua: {error}",
            )
        else:
            messages.success(
                request,
                f"{exam.title} exam create ho gaya.",
            )
            return redirect("exam_date_sheet", exam_id=exam.id)

    exams = Exam.objects.select_related(
        "institution",
        "grade_policy",
    ).order_by(
        "-start_date",
    )

    return render(
        request,
        "exams/exam_setup.html",
        {
            "institutions": institutions,
            "grade_policies": grade_policies,
            "exams": exams,
            "exam_types": Exam.EXAM_TYPE_CHOICES,
            "status_choices": Exam.STATUS_CHOICES,
        },
    )


@login_required
def teacher_exam_list(request):
    """Sirf logged-in teacher ke assigned courses ke exam subjects."""
    subjects = (
        ExamSubject.objects.select_related("exam", "course")
        .filter(course__teacher=request.user)
        .order_by("-exam__start_date", "exam_date", "course__code")
    )

    return render(
        request,
        "exams/teacher_exam_list.html",
        {"subjects": subjects},
    )


@login_required
def enter_exam_marks(request, subject_id):
    """Teacher draft marks save karta hai; locked subject edit nahi hota."""
    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course"),
        pk=subject_id,
        course__teacher=request.user,
    )

    enrollments = list(
        Enrollment.objects.filter(course=subject.course)
        .select_related("student", "student__user")
        .order_by("student__student_id")
    )
    marks_by_student_id = {
        mark.student_id: mark
        for mark in subject.marks.select_related("student")
    }

    for enrollment in enrollments:
        enrollment.exam_mark = marks_by_student_id.get(enrollment.student_id)

    if request.method == "POST":
        if subject.marks_locked:
            messages.error(request, "Marks locked hain; ab edit nahi ho sakte.")
            return redirect("enter_exam_marks", subject_id=subject.id)

        try:
            with transaction.atomic():
                for enrollment in enrollments:
                    student_id = enrollment.student_id
                    is_absent = (
                        request.POST.get(f"absent_{student_id}") == "on"
                    )
                    mark = marks_by_student_id.get(student_id)

                    if mark is None:
                        mark = ExamMark(
                            exam_subject=subject,
                            student=enrollment.student,
                        )

                    mark.is_absent = is_absent
                    mark.theory_marks = (
                        Decimal("0")
                        if is_absent
                        else _parse_marks(
                            request.POST.get(f"theory_{student_id}")
                        )
                    )
                    mark.practical_marks = (
                        Decimal("0")
                        if is_absent
                        else _parse_marks(
                            request.POST.get(f"practical_{student_id}")
                        )
                    )
                    mark.entered_by = request.user
                    mark.full_clean()
                    mark.save()

                _write_exam_audit(
                    actor=request.user,
                    action="marks_saved",
                    subject=subject,
                    details={
                        "source": "manual_form",
                        "student_count": len(enrollments),
                    },
                )

        except (InvalidOperation, ValidationError) as error:
            messages.error(request, f"Marks save nahi hue: {error}")
        else:
            messages.success(request, "Draft marks successfully save ho gaye.")

        return redirect("enter_exam_marks", subject_id=subject.id)

    return render(
        request,
        "exams/enter_exam_marks.html",
        {
            "subject": subject,
            "enrollments": enrollments,
        },
    )


@login_required
def submit_exam_marks(request, subject_id):
    """Complete marks ko lock kar ke admin approval queue mein bhejta hai."""
    if request.method != "POST":
        return redirect("enter_exam_marks", subject_id=subject_id)

    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course"),
        pk=subject_id,
        course__teacher=request.user,
    )

    if subject.marks_locked:
        messages.info(request, "Marks pehle hi locked hain.")
        return redirect("teacher_exam_list")

    enrolled_count = Enrollment.objects.filter(course=subject.course).count()
    entered_count = subject.marks.count()

    if enrolled_count != entered_count:
        messages.error(
            request,
            "Pehle har enrolled student ke marks save karein, phir submit karein.",
        )
        return redirect("enter_exam_marks", subject_id=subject.id)

    subject.marks_locked = True
    subject.save(update_fields=("marks_locked", "updated_at"))

    _refresh_exam_status(subject.exam)
    _write_exam_audit(
        actor=request.user,
        action="marks_submitted",
        subject=subject,
        details={
            "enrolled_student_count": enrolled_count,
        },
    )

    messages.success(
        request,
        "Marks submit aur lock ho gaye. Admin approval ke liye bhej diye gaye.",
    )
    return redirect("teacher_exam_list")


@admin_required
def exam_date_sheet(request, exam_id):
    exam = get_object_or_404(
        Exam.objects.select_related("institution"),
        pk=exam_id,
    )

    courses = Course.objects.filter(
        institution=exam.institution,
    ).order_by("semester", "code")

    if request.method == "POST":
        try:
            subject = ExamSubject(
                exam=exam,
                course_id=request.POST.get("course"),
                exam_date=_parse_date(request.POST.get("exam_date", "")),
                start_time=_parse_time(request.POST.get("start_time", "")),
                end_time=_parse_time(request.POST.get("end_time", "")),
                room=request.POST.get("room", "").strip(),
                theory_max_marks=int(
                    request.POST.get("theory_max_marks", 0)
                ),
                practical_max_marks=int(
                    request.POST.get("practical_max_marks", 0)
                ),
                passing_marks=int(
                    request.POST.get("passing_marks", 0)
                ),
            )

            subject.full_clean()
            subject.save()

        except (
            ValueError,
            TypeError,
            ValidationError,
        ) as error:
            messages.error(
                request,
                f"Subject date sheet save nahi hui: {error}",
            )
        else:
            if exam.status == "draft":
                exam.status = "scheduled"
                exam.save(update_fields=("status", "updated_at"))

            enrollments = Enrollment.objects.filter(
                course=subject.course,
            ).select_related("student__user")

            notification_title = "Exam Date Sheet Updated"
            notification_message = (
                f"{subject.exam.title}: {subject.course.code} ka exam "
                f"{subject.exam_date:%d %b %Y} ko "
                f"{subject.start_time:%I:%M %p} par {subject.room or 'TBA'} mein hai."
            )

            for enrollment in enrollments:
                _send_exam_notification(
                    user=enrollment.student.user,
                    title=notification_title,
                    message=notification_message,
                    link="/exams/student/date-sheet/",
                )

            messages.success(
                request,
                f"{subject.course.code} date sheet mein add ho gaya.",
            )

        return redirect("exam_date_sheet", exam_id=exam.id)

    subjects = exam.subjects.select_related(
        "course",
        "course__teacher",
    )

    return render(
        request,
        "exams/exam_date_sheet.html",
        {
            "exam": exam,
            "courses": courses,
            "subjects": subjects,
        },
    )


@admin_required
def admin_result_approval(request):
    """Admin ke liye teacher-submitted subjects ki approval queue."""
    subject_status = request.GET.get("status", "submitted")
    subjects = (
        ExamSubject.objects.select_related(
            "exam",
            "course",
            "course__teacher",
        )
        .filter(marks_locked=True)
        .order_by("-exam__start_date", "course__code")
    )

    if subject_status == "submitted":
        subjects = subjects.filter(marks_approved=False)
    elif subject_status == "approved":
        subjects = subjects.filter(
            marks_approved=True,
            results_published=False,
        )
    elif subject_status == "published":
        subjects = subjects.filter(results_published=True)

    return render(
        request,
        "exams/admin_result_approval.html",
        {
            "subjects": subjects,
            "subject_status": subject_status,
            "submitted_count": ExamSubject.objects.filter(
                marks_locked=True,
                marks_approved=False,
            ).count(),
            "approved_count": ExamSubject.objects.filter(
                marks_approved=True,
                results_published=False,
            ).count(),
            "published_count": ExamSubject.objects.filter(
                results_published=True,
            ).count(),
        },
    )


@admin_required
def admin_review_exam_marks(request, subject_id):
    """Ek submitted subject ke student marks aur calculated result details."""
    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course", "course__teacher"),
        pk=subject_id,
        marks_locked=True,
    )
    marks = subject.marks.select_related("student", "student__user")

    return render(
        request,
        "exams/admin_review_exam_marks.html",
        {
            "subject": subject,
            "marks": marks,
        },
    )


@admin_required
def approve_exam_marks(request, subject_id):
    """Admin teacher ke locked marks ko approve karta hai."""
    if request.method != "POST":
        return redirect("admin_review_exam_marks", subject_id=subject_id)

    subject = get_object_or_404(ExamSubject, pk=subject_id, marks_locked=True)

    if subject.marks_approved:
        messages.info(request, "Ye marks pehle hi approve ho chuke hain.")
    else:
        subject.marks_approved = True
        subject.approved_by = request.user
        subject.approved_at = timezone.now()
        subject.save(
            update_fields=(
                "marks_approved",
                "approved_by",
                "approved_at",
                "updated_at",
            )
        )
        _refresh_exam_status(subject.exam)
        _write_exam_audit(
            actor=request.user,
            action="marks_approved",
            subject=subject,
            details={
                "approved_mark_count": subject.marks.count(),
            },
        )
        messages.success(request, "Marks approve ho gaye. Ab result publish kiya ja sakta hai.")

    return redirect("admin_review_exam_marks", subject_id=subject.id)


@admin_required
def publish_exam_results(request, subject_id):
    """Approved course result ko student result portal ke liye publish karta hai."""
    if request.method != "POST":
        return redirect("admin_review_exam_marks", subject_id=subject_id)

    subject = get_object_or_404(ExamSubject, pk=subject_id, marks_locked=True)

    if not subject.marks_approved:
        messages.error(request, "Publish se pehle admin approval zaroori hai.")
        return redirect("admin_review_exam_marks", subject_id=subject.id)

    if subject.results_published:
        messages.info(request, "Ye result pehle hi publish ho chuka hai.")
    else:
        subject.results_published = True
        subject.published_by = request.user
        subject.published_at = timezone.now()
        subject.save(
            update_fields=(
                "results_published",
                "published_by",
                "published_at",
                "updated_at",
            )
        )

        published_marks = ExamMark.objects.filter(
            exam_subject=subject,
        ).select_related("student__user")

        notification_title = "Exam Result Published"
        notification_message = (
            f"{subject.exam.title} ka {subject.course.code} result "
            "publish ho gaya hai. Apna Result Card dekhein."
        )

        for mark in published_marks:
            _send_exam_notification(
                user=mark.student.user,
                title=notification_title,
                message=notification_message,
                link=f"/exams/student/results/{subject.exam_id}/",
            )

        _refresh_exam_status(subject.exam)
        _write_exam_audit(
            actor=request.user,
            action="results_published",
            subject=subject,
            details={
                "published_mark_count": published_marks.count(),
            },
        )
        messages.success(
            request,
            "Result publish ho gaya aur students ko notification bhej di gayi.",
        )

    return redirect("admin_review_exam_marks", subject_id=subject.id)


# ============================================================
# Student Portal: Date Sheet, Published Results and Transcript
# ============================================================


def _student_profile_for_request(request):
    """Logged-in user ka apna student profile return karta hai."""
    return get_object_or_404(StudentProfile, user=request.user)

def _default_grade_details(percentage):
    """
    Existing default AI LMS scale.

    Ye purane exams aur un exams ke liye use hogi
    jin mein admin ne policy select nahi ki.
    """

    if percentage >= 85:
        return "A", Decimal("4.00")

    if percentage >= 80:
        return "A-", Decimal("3.70")

    if percentage >= 75:
        return "B+", Decimal("3.30")

    if percentage >= 70:
        return "B", Decimal("3.00")

    if percentage >= 65:
        return "B-", Decimal("2.70")

    if percentage >= 60:
        return "C+", Decimal("2.30")

    if percentage >= 55:
        return "C", Decimal("2.00")

    if percentage >= 50:
        return "D", Decimal("1.00")

    return "F", Decimal("0.00")


def _grade_details(mark):
    """
    Exam ki selected GradePolicy se grade calculate karta hai.

    Agar old exam mein grade policy blank hai,
    to existing default scale use hogi.
    """

    policy = mark.exam_subject.exam.grade_policy

    if policy and policy.rules.exists():
        return policy.grade_for_percentage(
            mark.percentage,
        )

    return _default_grade_details(
        mark.percentage,
    )


def _attach_result_calculations(marks):
    """
    Result Card, Transcript, PDF aur Class Result Sheet
    ke liye calculated fields attach karta hai.
    """

    for mark in marks:
        grade, grade_point = _grade_details(mark)

        mark.grade = grade
        mark.grade_point = grade_point
        mark.result_status = (
            "Pass"
            if mark.is_passed
            else "Fail"
        )
        mark.credit_hours = (
            mark.exam_subject.course.credits
            or 0
        )
        mark.quality_points = (
            mark.grade_point
            * mark.credit_hours
        )

    return marks


@login_required
def student_date_sheet(request):
    """Student ko sirf apne enrolled courses ki date sheet dikhata hai."""
    student = _student_profile_for_request(request)
    selected_exam_id = request.GET.get("exam")

    subjects = (
        ExamSubject.objects.select_related("exam", "course", "course__teacher")
        .filter(course__enrollments__student=student)
        .order_by("exam__start_date", "exam_date", "start_time", "course__code")
        .distinct()
    )
    exams = (
        Exam.objects.filter(subjects__course__enrollments__student=student)
        .distinct()
        .order_by("-start_date", "title")
    )

    if selected_exam_id:
        subjects = subjects.filter(exam_id=selected_exam_id)

    return render(
        request,
        "exams/student_date_sheet.html",
        {
            "student": student,
            "subjects": subjects,
            "exams": exams,
            "selected_exam_id": selected_exam_id,
            "active_page": "exam_date_sheet",
        },
    )


@admin_required
def admin_roll_number_slips(request):
    """
    Admin exam select karke us exam ke enrolled students
    ki Roll Number Slips generate aur manage karta hai.
    """

    exams = (
        Exam.objects.filter(
            subjects__isnull=False,
        )
        .distinct()
        .order_by(
            "-start_date",
            "title",
        )
    )

    selected_exam_id = (
        request.GET.get("exam")
        or request.POST.get("exam")
    )

    selected_exam = None
    slips = ExamRollNumberSlip.objects.none()

    if selected_exam_id:
        selected_exam = get_object_or_404(
            exams,
            pk=selected_exam_id,
        )

        slips = (
            ExamRollNumberSlip.objects.filter(
                exam=selected_exam,
            )
            .select_related(
                "student",
                "student__user",
            )
            .order_by(
                "student__student_id",
            )
        )

    if request.method == "POST":
        if not selected_exam:
            messages.error(
                request,
                "Pehle exam select karein.",
            )
            return redirect(
                "admin_roll_number_slips",
            )

        enrolled_students = (
    StudentProfile.objects.filter(
        user__institution=selected_exam.institution,
        course_enrollments__course__exam_subjects__exam=selected_exam,
    )
    .select_related(
        "user",
    )
    .distinct()
    .order_by(
        "student_id",
    )
)
        created_count = 0

        with transaction.atomic():
            for index, student in enumerate(
                enrolled_students,
                start=1,
            ):
                roll_number = (
                    f"{selected_exam.institution.code}-"
                    f"{selected_exam.exam_type.upper()}-"
                    f"{selected_exam.id:03d}-"
                    f"{index:04d}"
                )

                _, created = (
                    ExamRollNumberSlip.objects.get_or_create(
                        exam=selected_exam,
                        student=student,
                        defaults={
                            "roll_number": roll_number,
                            "issued_by": request.user,
                        },
                    )
                )

                if created:
                    created_count += 1

        if created_count:
            messages.success(
                request,
                f"{created_count} Roll Number Slip generate ho gayi hain.",
            )
        else:
            messages.info(
                request,
                "Is exam ki tamam eligible Roll Number Slips "
                "pehle se generate hain.",
            )

        return redirect(
            f"{request.path}?exam={selected_exam.id}",
        )

    return render(
        request,
        "exams/admin_roll_number_slips.html",
        {
            "exams": exams,
            "selected_exam": selected_exam,
            "selected_exam_id": (
                selected_exam.id
                if selected_exam
                else None
            ),
            "slips": slips,
        },
    )
@login_required
def student_roll_number_slips(request):
    """
    Logged-in student ko apni active Roll Number Slips
    ki list dikhata hai.
    """

    student = _student_profile_for_request(request)

    slips = (
        ExamRollNumberSlip.objects
        .select_related(
            "exam",
            "exam__institution",
            "student",
            "student__user",
        )
        .filter(
            student=student,
            is_active=True,
        )
        .order_by(
            "-exam__start_date",
            "exam__title",
        )
    )

    return render(
        request,
        "exams/student_roll_number_slips.html",
        {
            "student": student,
            "slips": slips,
            "active_page": "exam_roll_number_slips",
        },
    )
@login_required
def student_roll_number_slip(request, slip_id):
    """
    Logged-in student ko sirf apni active Roll Number Slip
    ka printable detail page dikhata hai.
    """

    student = _student_profile_for_request(request)

    slip = get_object_or_404(
        ExamRollNumberSlip.objects.select_related(
            "exam",
            "exam__institution",
            "student",
            "student__user",
        ),
        pk=slip_id,
        student=student,
        is_active=True,
    )

    subjects = (
        ExamSubject.objects.select_related(
            "course",
        )
        .filter(
            exam=slip.exam,
            course__enrollments__student=student,
        )
        .distinct()
        .order_by(
            "exam_date",
            "start_time",
            "course__code",
        )
    )

    return render(
        request,
        "exams/student_roll_number_slip_detail.html",
        {
            "student": student,
            "slip": slip,
            "subjects": subjects,
            "institution": slip.exam.institution,
            "active_page": "exam_roll_number_slips",
        },
    )


@login_required
def student_published_results(request):
    """Student ko sirf admin-published exam results ki list deta hai."""
    student = _student_profile_for_request(request)
    marks = (
        ExamMark.objects.select_related("exam_subject__exam", "exam_subject__course")
        .filter(student=student, exam_subject__results_published=True)
        .order_by("-exam_subject__exam__start_date", "exam_subject__course__code")
    )

    exams_by_id = {}
    for mark in marks:
        exam = mark.exam_subject.exam
        exams_by_id.setdefault(exam.id, exam)

    return render(
        request,
        "exams/student_results.html",
        {
            "student": student,
            "exams": list(exams_by_id.values()),
            "published_marks_count": marks.count(),
            "active_page": "results",
        },
    )


@login_required
def student_result_card(request, exam_id):
    """Ek exam ka official published Result Card."""
    student = _student_profile_for_request(request)
    exam = get_object_or_404(Exam, pk=exam_id)
    marks = list(
        ExamMark.objects.select_related("exam_subject__course")
        .filter(
            student=student,
            exam_subject__exam=exam,
            exam_subject__results_published=True,
        )
        .order_by("exam_subject__course__code")
    )

    if not marks:
        messages.error(request, "Is exam ka result abhi publish nahi hua.")
        return redirect("student_published_results")

    _attach_result_calculations(marks)
    total_obtained = sum(
        (mark.total_obtained_marks for mark in marks),
        Decimal("0"),
    )
    total_maximum = sum(
        (Decimal(mark.exam_subject.total_max_marks) for mark in marks),
        Decimal("0"),
    )
    overall_percentage = (
        round((float(total_obtained) / float(total_maximum)) * 100, 2)
        if total_maximum
        else 0
    )
    total_credits = sum((mark.credit_hours for mark in marks), 0)
    total_quality_points = sum(
        (mark.quality_points for mark in marks),
        Decimal("0"),
    )
    sgpa = (
        (total_quality_points / total_credits)
        if total_credits
        else Decimal("0")
    )

    return render(
        request,
        "exams/student_result_card.html",
        {
            "student": student,
            "exam": exam,
            "marks": marks,
            "total_obtained": total_obtained,
            "total_maximum": total_maximum,
            "overall_percentage": overall_percentage,
            "overall_status": "Pass" if all(mark.is_passed for mark in marks) else "Fail",
            "sgpa": sgpa,
            "active_page": "results",
        },
    )


@login_required
def student_transcript(request):
    """Student ka all published exam marks ka downloadable/printable transcript."""
    student = _student_profile_for_request(request)
    marks = list(
        ExamMark.objects.select_related("exam_subject__exam", "exam_subject__course")
        .filter(student=student, exam_subject__results_published=True)
        .order_by(
            "exam_subject__exam__academic_session",
            "exam_subject__exam__start_date",
            "exam_subject__course__code",
        )
    )
    _attach_result_calculations(marks)

    total_credits = sum((mark.credit_hours for mark in marks), 0)
    total_quality_points = sum(
        (mark.quality_points for mark in marks),
        Decimal("0"),
    )
    cgpa = (
        (total_quality_points / total_credits)
        if total_credits
        else Decimal("0")
    )

    return render(
        request,
        "exams/student_transcript.html",
        {
            "student": student,
            "marks": marks,
            "total_credits": total_credits,
            "total_quality_points": total_quality_points,
            "cgpa": cgpa,
            "active_page": "results",
        },
    )


@login_required
def student_result_pdf(request, exam_id):
    """Published result card ka actual downloadable PDF."""
    student = _student_profile_for_request(request)
    exam = get_object_or_404(Exam, pk=exam_id)
    marks = list(
        ExamMark.objects.select_related("exam_subject__course")
        .filter(
            student=student,
            exam_subject__exam=exam,
            exam_subject__results_published=True,
        )
        .order_by("exam_subject__course__code")
    )

    if not marks:
        messages.error(request, "Is exam ka published result available nahi hai.")
        return redirect("student_published_results")

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError:
        messages.error(
            request,
            "PDF feature ke liye pehle 'pip install reportlab' chalayein.",
        )
        return redirect("student_result_card", exam_id=exam.id)

    _attach_result_calculations(marks)
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="{exam.title.replace(" ", "_")}_{student.student_id}.pdf"'
    )

    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    story = [
        Paragraph("AI LMS Result Card", styles["Title"]),
        Paragraph(
            f"<b>Student:</b> {student.user.get_full_name() or student.user.username} "
            f"&nbsp;&nbsp; <b>ID:</b> {student.student_id}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>Exam:</b> {exam.title} — {exam.academic_session}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]
    rows = [["Course", "Theory", "Practical", "Total", "%", "Grade", "Status"]]
    for mark in marks:
        rows.append(
            [
                mark.exam_subject.course.code,
                str(mark.theory_marks),
                str(mark.practical_marks),
                f"{mark.total_obtained_marks}/{mark.exam_subject.total_max_marks}",
                f"{mark.percentage}%",
                mark.grade,
                mark.result_status,
            ]
        )

    table = Table(
        rows,
        colWidths=[1.2 * inch, .7 * inch, .7 * inch, .9 * inch, .55 * inch, .55 * inch, .7 * inch],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123a7e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#cbd9ea")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f7fc")]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 14))
    story.append(
        Paragraph("Computer generated result card — AI LMS", styles["Normal"])
    )
    document.build(story)
    return response


@admin_required
def admin_class_result_sheet(request):
    """Published subjects ka class-wise result sheet; ranking intentionally included nahi hai."""
    exams = Exam.objects.filter(subjects__results_published=True).distinct().order_by(
        "-start_date",
        "title",
    )
    selected_exam_id = request.GET.get("exam")
    selected_exam = None
    rows = []

    if selected_exam_id:
        selected_exam = get_object_or_404(exams, pk=selected_exam_id)
        marks = list(
            ExamMark.objects.select_related(
                "student",
                "student__user",
                "exam_subject__course",
            )
            .filter(
                exam_subject__exam=selected_exam,
                exam_subject__results_published=True,
            )
            .order_by("student__student_id", "exam_subject__course__code")
        )
        students = {}
        for mark in marks:
            _attach_result_calculations([mark])
            row = students.setdefault(
                mark.student_id,
                {
                    "student": mark.student,
                    "marks": [],
                    "total_obtained": Decimal("0"),
                    "total_maximum": Decimal("0"),
                    "all_passed": True,
                },
            )
            row["marks"].append(mark)
            row["total_obtained"] += mark.total_obtained_marks
            row["total_maximum"] += Decimal(mark.exam_subject.total_max_marks)
            row["all_passed"] = row["all_passed"] and mark.is_passed

        for row in students.values():
            row["percentage"] = (
                round(
                    (float(row["total_obtained"]) / float(row["total_maximum"])) * 100,
                    2,
                )
                if row["total_maximum"]
                else 0
            )
            row["status"] = "Pass" if row["all_passed"] else "Fail"
            rows.append(row)

    return render(
        request,
        "exams/admin_class_result_sheet.html",
        {
            "exams": exams,
            "selected_exam": selected_exam,
            "selected_exam_id": selected_exam_id,
            "rows": rows,
        },
    )


@login_required
def teacher_exam_attendance_list(request):
    """Teacher ko sirf apne assigned exam subjects ka attendance list deta hai."""
    subjects = (
        ExamSubject.objects.select_related("exam", "course")
        .filter(course__teacher=request.user)
        .order_by("-exam__start_date", "exam_date", "course__code")
    )
    return render(request, "exams/teacher_exam_attendance_list.html", {"subjects": subjects})


@login_required
def mark_exam_attendance(request, subject_id):
    """Assigned teacher exam day presence/absence mark karta hai."""
    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course"),
        pk=subject_id,
        course__teacher=request.user,
    )
    enrollments = list(
        Enrollment.objects.filter(course=subject.course)
        .select_related("student", "student__user")
        .order_by("student__student_id")
    )
    attendance_by_student = {
        record.student_id: record
        for record in subject.attendance_records.select_related("student")
    }

    if request.method == "POST":
        saved_attendance = []

        with transaction.atomic():
            for enrollment in enrollments:
                status = request.POST.get(
                    f"attendance_{enrollment.student_id}",
                    "present",
                )
                ExamAttendance.objects.update_or_create(
                    exam_subject=subject,
                    student=enrollment.student,
                    defaults={"status": status, "marked_by": request.user},
                )

                saved_attendance.append(
                    (enrollment.student.user, status)
                )

        for student_user, status in saved_attendance:
            attendance_status = (
                "Present"
                if status == "present"
                else "Absent"
            )

            _send_exam_notification(
                user=student_user,
                title="Exam Attendance Marked",
                message=(
                    f"{subject.exam.title}: {subject.course.code} ke exam mein "
                    f"aapki attendance {attendance_status} mark hui hai."
                ),
                link="/exams/student/date-sheet/",
            )

        messages.success(request, "Exam attendance successfully save ho gayi.")
        return redirect("mark_exam_attendance", subject_id=subject.id)

    for enrollment in enrollments:
        enrollment.exam_attendance = attendance_by_student.get(enrollment.student_id)

    return render(
        request,
        "exams/mark_exam_attendance.html",
        {"subject": subject, "enrollments": enrollments},
    )


@login_required
def student_rechecking_requests(request):
    """Student published marks ke liye rechecking request submit aur history dekh sakta hai."""
    student = _student_profile_for_request(request)
    published_marks = (
        ExamMark.objects.select_related("exam_subject__exam", "exam_subject__course")
        .filter(student=student, exam_subject__results_published=True)
        .order_by("-exam_subject__exam__start_date", "exam_subject__course__code")
    )

    if request.method == "POST":
        mark = get_object_or_404(
            published_marks,
            pk=request.POST.get("exam_mark"),
        )
        reason = request.POST.get("reason", "").strip()
        if not reason:
            messages.error(request, "Rechecking ka reason likhna zaroori hai.")
        elif RecheckingRequest.objects.filter(exam_mark=mark, student=student).exists():
            messages.error(request, "Is subject ke liye rechecking request pehle se mojood hai.")
        else:
            request_obj = RecheckingRequest(
                exam_mark=mark,
                student=student,
                reason=reason,
            )
            request_obj.full_clean()
            request_obj.save()
            messages.success(request, "Rechecking request admin ko bhej di gayi hai.")
        return redirect("student_rechecking_requests")

    request_by_mark_id = {
        request_obj.exam_mark_id: request_obj
        for request_obj in RecheckingRequest.objects.filter(student=student)
    }
    for mark in published_marks:
        mark.rechecking_request = request_by_mark_id.get(mark.id)

    return render(
        request,
        "exams/student_rechecking_requests.html",
        {"published_marks": published_marks, "active_page": "results"},
    )


@admin_required
def admin_rechecking_requests(request):
    """Admin all student rechecking requests review karta hai."""
    selected_status = request.GET.get("status", "pending")
    requests = RecheckingRequest.objects.select_related(
        "student",
        "student__user",
        "exam_mark__exam_subject__exam",
        "exam_mark__exam_subject__course",
    )
    if selected_status != "all":
        requests = requests.filter(status=selected_status)

    return render(
        request,
        "exams/admin_rechecking_requests.html",
        {
            "requests": requests,
            "selected_status": selected_status,
            "pending_count": RecheckingRequest.objects.filter(status="pending").count(),
        },
    )


@admin_required
def review_rechecking_request(request, request_id):
    """Admin request ko Under Review / Accepted / Rejected mark karta hai."""
    request_obj = get_object_or_404(RecheckingRequest, pk=request_id)
    if request.method == "POST":
        status = request.POST.get("status")
        if status not in dict(RecheckingRequest.STATUS_CHOICES):
            messages.error(request, "Invalid rechecking status.")
        else:
            try:
                with transaction.atomic():
                    if status == "accepted":
                        mark = request_obj.exam_mark
                        mark.theory_marks = _parse_marks(
                            request.POST.get("theory_marks")
                        )
                        mark.practical_marks = _parse_marks(
                            request.POST.get("practical_marks")
                        )
                        mark.is_absent = False
                        mark.full_clean()
                        mark.save()

                    request_obj.status = status
                    request_obj.admin_remarks = request.POST.get(
                        "admin_remarks",
                        "",
                    ).strip()
                    request_obj.reviewed_by = request.user
                    request_obj.reviewed_at = timezone.now()
                    request_obj.save()
            except (InvalidOperation, ValidationError) as error:
                messages.error(request, f"Rechecked marks save nahi hue: {error}")
                return redirect("review_rechecking_request", request_id=request_obj.id)

            messages.success(request, "Rechecking request update ho gayi.")
        return redirect("admin_rechecking_requests")

    return render(
        request,
        "exams/review_rechecking_request.html",
        {
            "request_obj": request_obj,
            "status_choices": RecheckingRequest.STATUS_CHOICES,
        },
    )


@login_required
def download_exam_marks_csv(request, subject_id):
    """Teacher ke assigned subject ke enrolled students ka CSV template download karta hai."""
    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course"),
        pk=subject_id,
        course__teacher=request.user,
    )

    if subject.marks_locked:
        messages.error(
            request,
            "Marks locked hain; ab CSV export/import allowed nahi hai.",
        )
        return redirect("enter_exam_marks", subject_id=subject.id)

    enrollments = (
        Enrollment.objects.filter(course=subject.course)
        .select_related("student", "student__user")
        .order_by("student__student_id")
    )
    marks_by_student_id = {
        mark.student_id: mark
        for mark in subject.marks.all()
    }

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        "attachment; "
        f'filename="{subject.exam.title}_{subject.course.code}_marks.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(
        [
            "Student ID",
            "Student Name",
            "Theory Marks",
            "Practical Marks",
            "Absent",
        ]
    )

    for enrollment in enrollments:
        mark = marks_by_student_id.get(enrollment.student_id)
        student_name = (
            enrollment.student.user.get_full_name()
            or enrollment.student.user.username
        )

        writer.writerow(
            [
                enrollment.student.student_id,
                student_name,
                mark.theory_marks if mark else 0,
                mark.practical_marks if mark else 0,
                "Yes" if mark and mark.is_absent else "No",
            ]
        )

    return response


@login_required
def import_exam_marks_csv(request, subject_id):
    """CSV ki tamam rows validate kar ke enrolled students ke draft marks save karta hai."""
    if request.method != "POST":
        return redirect("enter_exam_marks", subject_id=subject_id)

    subject = get_object_or_404(
        ExamSubject.objects.select_related("exam", "course"),
        pk=subject_id,
        course__teacher=request.user,
    )

    if subject.marks_locked:
        messages.error(request, "Marks locked hain; CSV import allowed nahi hai.")
        return redirect("enter_exam_marks", subject_id=subject.id)

    uploaded_file = request.FILES.get("marks_csv")

    if not uploaded_file:
        messages.error(request, "Pehle marks CSV file select karein.")
        return redirect("enter_exam_marks", subject_id=subject.id)

    if not uploaded_file.name.lower().endswith(".csv"):
        messages.error(request, "Sirf .csv format ki file upload karein.")
        return redirect("enter_exam_marks", subject_id=subject.id)

    required_columns = {
        "Student ID",
        "Theory Marks",
        "Practical Marks",
        "Absent",
    }
    present_values = {"yes", "y", "true", "1"}
    absent_values = {"no", "n", "false", "0", ""}

    enrollments = list(
        Enrollment.objects.filter(course=subject.course)
        .select_related("student", "student__user")
        .order_by("student__student_id")
    )
    enrollment_by_student_id = {
        enrollment.student.student_id: enrollment
        for enrollment in enrollments
    }
    existing_marks = {
        mark.student_id: mark
        for mark in subject.marks.select_related("student")
    }
    prepared_marks = []
    errors = []
    imported_student_ids = set()

    try:
        decoded_file = TextIOWrapper(
            uploaded_file.file,
            encoding="utf-8-sig",
        )
        reader = csv.DictReader(decoded_file)

        if not reader.fieldnames:
            raise ValueError("CSV file empty hai ya headers missing hain.")

        missing_columns = required_columns.difference(reader.fieldnames)

        if missing_columns:
            missing_text = ", ".join(sorted(missing_columns))
            raise ValueError(
                f"CSV headers missing hain: {missing_text}."
            )

        for row_number, row in enumerate(reader, start=2):
            student_id = (row.get("Student ID") or "").strip()

            if not student_id:
                errors.append(f"Row {row_number}: Student ID missing hai.")
                continue

            if student_id in imported_student_ids:
                errors.append(
                    f"Row {row_number}: {student_id} duplicate hai."
                )
                continue

            enrollment = enrollment_by_student_id.get(student_id)

            if enrollment is None:
                errors.append(
                    f"Row {row_number}: {student_id} is course ka enrolled student nahi hai."
                )
                continue

            imported_student_ids.add(student_id)
            absent_text = (row.get("Absent") or "").strip().lower()

            if absent_text in present_values:
                is_absent = True
            elif absent_text in absent_values:
                is_absent = False
            else:
                errors.append(
                    f"Row {row_number}: Absent mein Yes ya No likhein."
                )
                continue

            try:
                theory_marks = (
                    Decimal("0")
                    if is_absent
                    else _parse_marks(row.get("Theory Marks"))
                )
                practical_marks = (
                    Decimal("0")
                    if is_absent
                    else _parse_marks(row.get("Practical Marks"))
                )
            except InvalidOperation:
                errors.append(
                    f"Row {row_number}: Theory/Practical marks number mein likhein."
                )
                continue

            mark = existing_marks.get(enrollment.student_id)

            if mark is None:
                mark = ExamMark(
                    exam_subject=subject,
                    student=enrollment.student,
                )

            mark.theory_marks = theory_marks
            mark.practical_marks = practical_marks
            mark.is_absent = is_absent
            mark.entered_by = request.user

            try:
                mark.full_clean()
            except ValidationError as error:
                errors.append(f"Row {row_number}: {error}")
                continue

            prepared_marks.append(mark)

    except (UnicodeDecodeError, csv.Error, ValueError) as error:
        messages.error(request, f"CSV import nahi hui: {error}")
        return redirect("enter_exam_marks", subject_id=subject.id)

    missing_student_ids = (
        set(enrollment_by_student_id).difference(imported_student_ids)
    )

    if missing_student_ids:
        missing_text = ", ".join(sorted(missing_student_ids))
        errors.append(
            f"CSV mein ye enrolled Student ID missing hain: {missing_text}."
        )

    if errors:
        error_preview = " ".join(errors[:5])
        messages.error(
            request,
            f"Koi marks save nahi hue. {error_preview}",
        )
        return redirect("enter_exam_marks", subject_id=subject.id)

    with transaction.atomic():
        for mark in prepared_marks:
            mark.save()

        _write_exam_audit(
            actor=request.user,
            action="marks_imported",
            subject=subject,
            details={
                "source": "csv",
                "student_count": len(prepared_marks),
                "file_name": uploaded_file.name,
            },
        )

    messages.success(
        request,
        f"{len(prepared_marks)} students ke draft marks CSV se save ho gaye.",
    )
    return redirect("enter_exam_marks", subject_id=subject.id)

@admin_required
def admin_exam_audit_log(request):
    """
    Administration portal ke liye examination activity history.
    """

    selected_exam = request.GET.get(
        "exam",
        "",
    ).strip()

    selected_action = request.GET.get(
        "action",
        "",
    ).strip()

    logs = (
        ExamAuditLog.objects
        .select_related(
            "exam",
            "exam_subject",
            "exam_subject__course",
            "actor",
        )
        .order_by(
            "-created_at",
        )
    )

    if selected_exam:
        logs = logs.filter(
            exam_id=selected_exam,
        )

    if selected_action:
        logs = logs.filter(
            action=selected_action,
        )

    exams = Exam.objects.order_by(
        "-start_date",
        "title",
    )

    return render(
        request,
        "exams/admin_exam_audit_log.html",
        {
            "logs": logs,
            "exams": exams,
            "action_choices": ExamAuditLog.ACTION_CHOICES,
            "selected_exam": selected_exam,
            "selected_action": selected_action,
        },
    )