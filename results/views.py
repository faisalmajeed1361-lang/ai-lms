from decimal import Decimal, InvalidOperation
from io import BytesIO
from notifications.models import Notification
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from courses.models import Course, Enrollment
from students.models import StudentProfile

from .models import Result


# =========================================================
# LEGACY RESULT MODULE: EXAM AUDIT LOG HELPER
# =========================================================

def write_legacy_result_audit_log(request, result, created):
    """
    Purane Results module se save ya publish hone wale record ko
    related exam subject ke Exam Audit Log mein add karta hai.

    Agar course kisi exam date sheet mein included na ho, function
    silently return karta hai. Is tarah normal result upload fail nahi
    hota.
    """

    from exams.models import ExamAuditLog, ExamSubject

    exam_subject = (
        ExamSubject.objects
        .filter(course=result.course)
        .select_related("exam")
        .order_by("-exam__start_date", "-id")
        .first()
    )

    if not exam_subject:
        return

    if result.published:
        action = "results_published"
    else:
        action = "marks_saved"

    ExamAuditLog.objects.create(
        exam=exam_subject.exam,
        exam_subject=exam_subject,
        actor=request.user,
        action=action,
        details={
            "source": "legacy_results_upload",
            "result_id": result.id,
            "student_id": result.student.student_id,
            "course_code": result.course.code,
            "operation": "created" if created else "updated",
            "total_marks": result.total_marks,
            "obtained_marks": str(result.obtained_marks),
            "percentage": result.percentage,
            "grade": result.grade,
            "published": result.published,
        },
    )


# =========================================================
# TEACHER: UPLOAD / UPDATE RESULT
# =========================================================

@login_required
def upload_result(request):
    if getattr(request.user, "role", None) != "teacher":
        return redirect("student_dashboard")

    teacher_courses = Course.objects.filter(
        teacher=request.user
    ).order_by(
        "semester",
        "code"
    )

    selected_course = None
    students = StudentProfile.objects.none()

    course_id = (
        request.POST.get("course_id")
        or request.GET.get("course_id")
    )

    if course_id:
        selected_course = Course.objects.filter(
            id=course_id,
            teacher=request.user
        ).first()

        if selected_course:
            student_ids = Enrollment.objects.filter(
                course=selected_course
            ).values_list(
                "student_id",
                flat=True
            )

            students = StudentProfile.objects.filter(
                id__in=student_ids
            ).select_related(
                "user"
            ).order_by(
                "student_id"
            )

    if request.method == "POST":
        if not selected_course:
            messages.error(
                request,
                "Please select a valid course."
            )
            return redirect("upload_result")

        redirect_url = (
            f"/results/upload/"
            f"?course_id={selected_course.id}"
        )

        student_id = request.POST.get("student_id")
        total_marks_value = request.POST.get("total_marks")
        obtained_marks_value = request.POST.get(
            "obtained_marks"
        )

        published = (
            request.POST.get("published") == "on"
        )

        student = StudentProfile.objects.filter(
            id=student_id
        ).first()

        if not student:
            messages.error(
                request,
                "Please select a valid student."
            )
            return redirect(redirect_url)

        is_enrolled = Enrollment.objects.filter(
            student=student,
            course=selected_course
        ).exists()

        if not is_enrolled:
            messages.error(
                request,
                (
                    "This student is not enrolled "
                    "in the selected course."
                )
            )
            return redirect(redirect_url)

        try:
            total_marks = int(total_marks_value)

            obtained_marks = Decimal(
                obtained_marks_value
            )

        except (
            TypeError,
            ValueError,
            InvalidOperation
        ):
            messages.error(
                request,
                "Marks must be valid numeric values."
            )
            return redirect(redirect_url)

        if total_marks <= 0:
            messages.error(
                request,
                "Total marks must be greater than zero."
            )
            return redirect(redirect_url)

        if (
            obtained_marks < 0
            or obtained_marks > total_marks
        ):
            messages.error(
                request,
                (
                    "Obtained marks must be between "
                    "0 and total marks."
                )
            )
            return redirect(redirect_url)

        result, created = Result.objects.get_or_create(
            student=student,
            course=selected_course
        )

        was_already_published = result.published

        result.total_marks = total_marks
        result.obtained_marks = obtained_marks
        result.published = published

        # Model save() automatically calculates:
        # grade + grade_point
        result.save()

        # Legacy Results screen ki activity bhi Exam Audit Log
        # mein record hogi, agar is course ka exam subject exist karta hai.
        write_legacy_result_audit_log(
            request,
            result,
            created,
        )

        # ============================================
        # RESULT PUBLISHED NOTIFICATION
        # Sirf pehli dafa publish hone par notification
        # ============================================

        if result.published and not was_already_published:
            Notification.objects.create(
                user=result.student.user,
                notification_type="result",
                title="Result Published",
                message=(
                    f"Your result for "
                    f"{result.course.code} - "
                    f"{result.course.title} "
                    f"has been published."
                ),
                link="/results/student/",
            )

        action = "created" if created else "updated"

        messages.success(
            request,
            (
                f"Result {action} successfully for "
                f"{student.user.username}. "
                f"Percentage: {result.percentage}%, "
                f"Grade: {result.grade}, "
                f"GPA: {result.grade_point}"
            )
        )

        return redirect(redirect_url)

    context = {
        "teacher_courses": teacher_courses,
        "selected_course": selected_course,
        "students": students,
    }

    return render(
        request,
        "results/upload_result.html",
        context
    )


# =========================================================
# TRANSCRIPT DATA HELPER
# =========================================================

def build_transcript_data(student):
    results = Result.objects.filter(
        student=student,
        published=True
    ).select_related(
        "course"
    ).order_by(
        "course__semester",
        "course__code"
    )

    semester_groups = {}

    total_quality_points = 0.0
    total_credit_hours = 0
    total_obtained_marks = 0.0
    total_max_marks = 0.0
    passed_courses = 0
    failed_courses = 0

    for result in results:
        semester = str(result.course.semester)
        credits = int(result.course.credits or 0)
        grade_point = float(
            result.grade_point or 0
        )

        quality_points = (
            grade_point * credits
        )

        total_quality_points += quality_points
        total_credit_hours += credits

        total_obtained_marks += float(
            result.obtained_marks or 0
        )

        total_max_marks += float(
            result.total_marks or 0
        )

        if result.is_passed:
            passed_courses += 1
        else:
            failed_courses += 1

        if semester not in semester_groups:
            semester_groups[semester] = {
                "semester": semester,
                "results": [],
                "quality_points": 0.0,
                "credit_hours": 0,
                "obtained_marks": 0.0,
                "total_marks": 0.0,
            }

        semester_groups[semester][
            "results"
        ].append(result)

        semester_groups[semester][
            "quality_points"
        ] += quality_points

        semester_groups[semester][
            "credit_hours"
        ] += credits

        semester_groups[semester][
            "obtained_marks"
        ] += float(
            result.obtained_marks or 0
        )

        semester_groups[semester][
            "total_marks"
        ] += float(
            result.total_marks or 0
        )

    semester_data = []

    for semester, data in semester_groups.items():
        if data["credit_hours"] > 0:
            sgpa = round(
                data["quality_points"]
                / data["credit_hours"],
                2
            )
        else:
            sgpa = 0.0

        if data["total_marks"] > 0:
            semester_percentage = round(
                (
                    data["obtained_marks"]
                    / data["total_marks"]
                )
                * 100,
                2
            )
        else:
            semester_percentage = 0.0

        semester_data.append({
            "semester": semester,
            "results": data["results"],
            "sgpa": sgpa,
            "credit_hours": (
                data["credit_hours"]
            ),
            "obtained_marks": round(
                data["obtained_marks"],
                2
            ),
            "total_marks": round(
                data["total_marks"],
                2
            ),
            "percentage": semester_percentage,
        })

    def semester_sort_key(item):
        try:
            return int(item["semester"])
        except (TypeError, ValueError):
            return 999

    semester_data.sort(
        key=semester_sort_key
    )

    if total_credit_hours > 0:
        cgpa = round(
            total_quality_points
            / total_credit_hours,
            2
        )
    else:
        cgpa = 0.0

    if total_max_marks > 0:
        overall_percentage = round(
            (
                total_obtained_marks
                / total_max_marks
            )
            * 100,
            2
        )
    else:
        overall_percentage = 0.0

    if failed_courses == 0 and cgpa >= 2.0:
        academic_status = "Good Standing"
    elif cgpa >= 2.0:
        academic_status = (
            "Good Standing with Failed Course"
        )
    else:
        academic_status = "Academic Warning"

    return {
        "results": results,
        "semester_data": semester_data,
        "cgpa": cgpa,
        "total_credit_hours": total_credit_hours,
        "total_obtained_marks": round(
            total_obtained_marks,
            2
        ),
        "total_max_marks": round(
            total_max_marks,
            2
        ),
        "overall_percentage": (
            overall_percentage
        ),
        "passed_courses": passed_courses,
        "failed_courses": failed_courses,
        "published_courses": results.count(),
        "academic_status": academic_status,
    }


# =========================================================
# STUDENT: VIEW RESULTS
# =========================================================

@login_required
def student_results(request):
    if getattr(
        request.user,
        "role",
        None
    ) != "student":
        return redirect("teacher_dashboard")

    student = StudentProfile.objects.filter(
        user=request.user
    ).select_related(
        "user"
    ).first()

    if not student:
        messages.error(
            request,
            "Student profile not found."
        )

        return render(
            request,
            "results/student_results.html",
            {
                "student": None,
                "results": [],
                "semester_data": [],
                "cgpa": 0,
            }
        )

    transcript_data = build_transcript_data(
        student
    )

    return render(
        request,
        "results/student_results.html",
        {
            "student": student,
            **transcript_data,
        }
    )


# =========================================================
# STUDENT: OFFICIAL TRANSCRIPT
# =========================================================

@login_required
def student_transcript(request):
    if getattr(
        request.user,
        "role",
        None
    ) != "student":
        return redirect("teacher_dashboard")

    student = StudentProfile.objects.filter(
        user=request.user
    ).select_related(
        "user"
    ).first()

    if not student:
        messages.error(
            request,
            "Student profile not found."
        )
        return redirect("student_dashboard")

    transcript_data = build_transcript_data(
        student
    )

    return render(
        request,
        "results/student_transcript.html",
        {
            "student": student,
            **transcript_data,
        }
    )
@login_required
def student_transcript_pdf(request):
    if getattr(
        request.user,
        "role",
        None
    ) != "student":
        return redirect("teacher_dashboard")

    student = StudentProfile.objects.filter(
        user=request.user
    ).select_related(
        "user"
    ).first()

    if not student:
        return HttpResponse(
            "Student profile not found.",
            status=404
        )

    transcript_data = build_transcript_data(
        student
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Official Academic Transcript",
        author="AI LMS",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TranscriptTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "TranscriptSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569"),
    )

    story = []

    story.append(
        Paragraph(
            "AI LEARNING MANAGEMENT SYSTEM",
            title_style
        )
    )

    story.append(
        Paragraph(
            "OFFICIAL ACADEMIC TRANSCRIPT",
            title_style
        )
    )

    story.append(
        Paragraph(
            "This transcript contains published academic results.",
            subtitle_style
        )
    )

    story.append(
        Spacer(
            1,
            8 * mm
        )
    )

    full_name = (
        student.user.get_full_name()
        or student.user.username
    )

    student_information = [
        [
            "Student Name",
            full_name,
            "Student ID",
            student.student_id,
        ],
        [
            "Username",
            student.user.username,
            "Semester",
            getattr(
                student,
                "semester",
                "—"
            ),
        ],
        [
            "Email",
            student.user.email or "—",
            "Overall CGPA",
            str(transcript_data["cgpa"]),
        ],
    ]

    information_table = Table(
        student_information,
        colWidths=[
            35 * mm,
            60 * mm,
            35 * mm,
            60 * mm,
        ]
    )

    information_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#E2E8F0")
            ),
            (
                "BACKGROUND",
                (2, 0),
                (2, -1),
                colors.HexColor("#E2E8F0")
            ),
            (
                "FONTNAME",
                (0, 0),
                (0, -1),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (2, 0),
                (2, -1),
                "Helvetica-Bold"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#CBD5E1")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            ),
        ])
    )

    story.append(information_table)
    story.append(Spacer(1, 7 * mm))

    for semester in transcript_data["semester_data"]:
        story.append(
            Paragraph(
                (
                    f"Semester {semester['semester']} "
                    f"— SGPA: {semester['sgpa']}"
                ),
                styles["Heading2"]
            )
        )

        table_data = [
            [
                "Course Code",
                "Course Title",
                "Credit Hours",
                "Marks",
                "Percentage",
                "Grade",
                "Grade Point",
                "Status",
            ]
        ]

        for result in semester["results"]:
            status = (
                "Pass"
                if result.is_passed
                else "Fail"
            )

            table_data.append([
                result.course.code,
                result.course.title,
                str(result.course.credits),
                (
                    f"{result.obtained_marks} / "
                    f"{result.total_marks}"
                ),
                f"{result.percentage}%",
                result.grade,
                str(result.grade_point),
                status,
            ])

        result_table = Table(
            table_data,
            repeatRows=1,
            colWidths=[
                27 * mm,
                55 * mm,
                24 * mm,
                32 * mm,
                27 * mm,
                20 * mm,
                25 * mm,
                22 * mm,
            ]
        )

        result_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0F2A6B")
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER"
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#CBD5E1")
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#F8FAFC"),
                    ]
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
            ])
        )

        story.append(result_table)
        story.append(Spacer(1, 6 * mm))

    summary_data = [
        [
            "Total Credit Hours",
            str(
                transcript_data[
                    "total_credit_hours"
                ]
            ),
            "Overall CGPA",
            str(transcript_data["cgpa"]),
        ],
        [
            "Overall Marks",
            (
                f"{transcript_data['total_obtained_marks']} "
                f"/ {transcript_data['total_max_marks']}"
            ),
            "Overall Percentage",
            (
                f"{transcript_data['overall_percentage']}%"
            ),
        ],
        [
            "Passed Courses",
            str(
                transcript_data[
                    "passed_courses"
                ]
            ),
            "Failed Courses",
            str(
                transcript_data[
                    "failed_courses"
                ]
            ),
        ],
        [
            "Academic Status",
            transcript_data["academic_status"],
            "Published Courses",
            str(
                transcript_data[
                    "published_courses"
                ]
            ),
        ],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[
            42 * mm,
            48 * mm,
            42 * mm,
            48 * mm,
        ]
    )

    summary_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#DBEAFE")
            ),
            (
                "BACKGROUND",
                (2, 0),
                (2, -1),
                colors.HexColor("#DBEAFE")
            ),
            (
                "FONTNAME",
                (0, 0),
                (0, -1),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (2, 0),
                (2, -1),
                "Helvetica-Bold"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#CBD5E1")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            ),
        ])
    )

    story.append(
        Paragraph(
            "Academic Summary",
            styles["Heading2"]
        )
    )

    story.append(summary_table)
    story.append(Spacer(1, 10 * mm))

    story.append(
        Paragraph(
            (
                "System-generated transcript. "
                "Verification may be required from "
                "the university administration."
            ),
            subtitle_style
        )
    )

    document.build(story)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf"
    )

    response[
        "Content-Disposition"
    ] = (
        "attachment; "
        f'filename="transcript_{student.student_id}.pdf"'
    )

    return response