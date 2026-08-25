from decimal import Decimal
from django.http import HttpResponse
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from assignments.models import Assignment, AssignmentSubmission
from attendance.models import AttendanceRecord
from courses.models import Course, Enrollment
from presentations.models import (
    Presentation,
    PresentationSubmission,
)
from quizzes.models import Quiz, QuizAttempt


# =========================================================
# ROLE CHECK
# =========================================================

def is_teacher(user):
    return (
        getattr(user, "role", None) == "teacher"
        or user.is_staff
        or user.is_superuser
    )


# =========================================================
# GRADE CALCULATION
# 50% se kam = F
# =========================================================

def calculate_grade(percentage):
    percentage = float(percentage)

    if percentage >= 85:
        return "A"

    if percentage >= 80:
        return "A-"

    if percentage >= 75:
        return "B+"

    if percentage >= 70:
        return "B"

    if percentage >= 65:
        return "B-"

    if percentage >= 60:
        return "C+"

    if percentage >= 55:
        return "C"

    if percentage >= 50:
        return "D"

    return "F"


# =========================================================
# TEACHER COURSE GRADEBOOK
# =========================================================

@login_required
def course_gradebook(request, course_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can access the gradebook."
        )
        return redirect("student_dashboard")

    # Staff / Superuser kisi bhi course ko access kar sakta hai
    if request.user.is_staff or request.user.is_superuser:
        course = get_object_or_404(
            Course,
            id=course_id
        )
    else:
        course = get_object_or_404(
            Course,
            id=course_id,
            teacher=request.user
        )

    enrollments = Enrollment.objects.filter(
        course=course
    ).select_related(
        "student",
        "student__user"
    ).order_by(
        "student__student_id"
    )

    quizzes = Quiz.objects.filter(
        course=course,
        status="published"
    )

    assignments = Assignment.objects.filter(
        course=course
    )

    presentations = Presentation.objects.filter(
        course=course,
        status="published"
    )

    # =====================================================
    # MAXIMUM MARKS
    # =====================================================

    quiz_max_marks = sum(
        (
            Decimal(str(quiz.total_marks or 0))
            for quiz in quizzes
        ),
        Decimal("0.00")
    )

    assignment_max_marks = sum(
        (
            Decimal(str(assignment.total_marks or 0))
            for assignment in assignments
        ),
        Decimal("0.00")
    )

    presentation_max_marks = sum(
        (
            Decimal(str(presentation.total_marks or 0))
            for presentation in presentations
        ),
        Decimal("0.00")
    )

    attendance_max_marks = Decimal("10.00")

    overall_max_marks = (
        quiz_max_marks
        + assignment_max_marks
        + presentation_max_marks
        + attendance_max_marks
    )

    gradebook_rows = []

    class_total = Decimal("0.00")
    pass_count = 0
    fail_count = 0

    # =====================================================
    # EACH STUDENT CALCULATION
    # =====================================================

    for enrollment in enrollments:
        student_profile = enrollment.student
        student_user = student_profile.user

        # -------------------------------------------------
        # QUIZ MARKS
        # -------------------------------------------------

        quiz_attempts = QuizAttempt.objects.filter(
            student=student_user,
            quiz__course=course,
            quiz__status="published",
            is_submitted=True
        )

        quiz_marks = sum(
            (
                Decimal(str(attempt.score or 0))
                for attempt in quiz_attempts
            ),
            Decimal("0.00")
        )

        if quiz_marks > quiz_max_marks:
            quiz_marks = quiz_max_marks

        # -------------------------------------------------
        # ASSIGNMENT MARKS
        # -------------------------------------------------

        assignment_submissions = (
            AssignmentSubmission.objects.filter(
                student=student_profile,
                assignment__course=course,
                checked=True
            )
        )

        assignment_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in assignment_submissions
            ),
            Decimal("0.00")
        )

        if assignment_marks > assignment_max_marks:
            assignment_marks = assignment_max_marks

        # -------------------------------------------------
        # PRESENTATION MARKS
        # -------------------------------------------------

        presentation_submissions = (
            PresentationSubmission.objects.filter(
                student=student_user,
                presentation__course=course,
                presentation__status="published"
            )
        )

        presentation_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in presentation_submissions
            ),
            Decimal("0.00")
        )

        if presentation_marks > presentation_max_marks:
            presentation_marks = presentation_max_marks

        # -------------------------------------------------
        # ATTENDANCE
        # -------------------------------------------------

        attendance_records = AttendanceRecord.objects.filter(
            student=student_profile,
            session__course=course
        )

        total_attendance_records = attendance_records.count()

        present_records = attendance_records.filter(
            status="present"
        ).count()

        absent_records = attendance_records.filter(
            status="absent"
        ).count()

        if total_attendance_records > 0:
            attendance_percentage = (
                Decimal(str(present_records))
                / Decimal(str(total_attendance_records))
            ) * Decimal("100")

            attendance_percentage = (
                attendance_percentage.quantize(
                    Decimal("0.01")
                )
            )

            attendance_marks = (
                attendance_percentage
                / Decimal("100")
            ) * attendance_max_marks

            attendance_marks = attendance_marks.quantize(
                Decimal("0.01")
            )

        else:
            attendance_percentage = Decimal("0.00")
            attendance_marks = Decimal("0.00")

        # -------------------------------------------------
        # TOTAL / PERCENTAGE / GRADE / STATUS
        # -------------------------------------------------

        obtained_total = (
            quiz_marks
            + assignment_marks
            + presentation_marks
            + attendance_marks
        ).quantize(
            Decimal("0.01")
        )

        if overall_max_marks > 0:
            percentage = (
                obtained_total
                / overall_max_marks
            ) * Decimal("100")

            percentage = percentage.quantize(
                Decimal("0.01")
            )

        else:
            percentage = Decimal("0.00")

        grade = calculate_grade(percentage)

        is_passed = (
            percentage >= Decimal("50.00")
        )

        status = (
            "Pass"
            if is_passed
            else "Fail"
        )

        if is_passed:
            pass_count += 1
        else:
            fail_count += 1

        class_total += obtained_total

        gradebook_rows.append({
            "student": student_profile,
            "student_user": student_user,

            "quiz_marks": quiz_marks,
            "quiz_max_marks": quiz_max_marks,

            "assignment_marks": assignment_marks,
            "assignment_max_marks": assignment_max_marks,

            "presentation_marks": presentation_marks,
            "presentation_max_marks": presentation_max_marks,

            "total_attendance_records": total_attendance_records,
            "present_records": present_records,
            "absent_records": absent_records,
            "attendance_percentage": attendance_percentage,
            "attendance_marks": attendance_marks,
            "attendance_max_marks": attendance_max_marks,

            "obtained_total": obtained_total,
            "overall_max_marks": overall_max_marks,

            "percentage": percentage,
            "grade": grade,
            "status": status,
            "is_passed": is_passed,
        })

    # =====================================================
    # STUDENT RANKING
    # =====================================================

    gradebook_rows.sort(
        key=lambda row: (
            row["percentage"],
            row["obtained_total"]
        ),
        reverse=True
    )

    previous_percentage = None
    previous_total = None

    current_position = 0
    display_rank = 0

    for row in gradebook_rows:
        current_position += 1

        if (
            row["percentage"] != previous_percentage
            or row["obtained_total"] != previous_total
        ):
            display_rank = current_position

        row["rank"] = display_rank

        previous_percentage = row["percentage"]
        previous_total = row["obtained_total"]

    top_three_students = gradebook_rows[:3]

    # =====================================================
    # TOPPER / HIGHEST
    # =====================================================

    if gradebook_rows:
        topper = gradebook_rows[0]["student"]

        highest_marks = (
            gradebook_rows[0]["obtained_total"]
        )

        highest_percentage = (
            gradebook_rows[0]["percentage"]
        )

    else:
        topper = None
        highest_marks = Decimal("0.00")
        highest_percentage = Decimal("0.00")

    # =====================================================
    # CLASS STATISTICS
    # =====================================================

    total_students = enrollments.count()

    if total_students > 0:
        class_average_marks = (
            class_total
            / Decimal(str(total_students))
        ).quantize(
            Decimal("0.01")
        )

        if overall_max_marks > 0:
            class_average_percentage = (
                class_average_marks
                / overall_max_marks
            ) * Decimal("100")

            class_average_percentage = (
                class_average_percentage.quantize(
                    Decimal("0.01")
                )
            )

        else:
            class_average_percentage = Decimal("0.00")

    else:
        class_average_marks = Decimal("0.00")
        class_average_percentage = Decimal("0.00")

    # =====================================================
    # PASS / FAIL PERCENTAGE
    # =====================================================

    if total_students > 0:
        pass_percentage = (
            Decimal(str(pass_count))
            / Decimal(str(total_students))
        ) * Decimal("100")

        pass_percentage = pass_percentage.quantize(
            Decimal("0.01")
        )

        fail_percentage = (
            Decimal(str(fail_count))
            / Decimal(str(total_students))
        ) * Decimal("100")

        fail_percentage = fail_percentage.quantize(
            Decimal("0.01")
        )

    else:
        pass_percentage = Decimal("0.00")
        fail_percentage = Decimal("0.00")

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {
        "course": course,

        "gradebook_rows": gradebook_rows,
        "top_three_students": top_three_students,

        "quiz_max_marks": quiz_max_marks,
        "assignment_max_marks": assignment_max_marks,
        "presentation_max_marks": presentation_max_marks,
        "attendance_max_marks": attendance_max_marks,
        "overall_max_marks": overall_max_marks,

        "total_students": total_students,
        "total_quizzes": quizzes.count(),
        "total_assignments": assignments.count(),
        "total_presentations": presentations.count(),

        "class_average_marks": class_average_marks,
        "class_average_percentage": class_average_percentage,

        "highest_marks": highest_marks,
        "highest_percentage": highest_percentage,
        "topper": topper,

        "pass_count": pass_count,
        "fail_count": fail_count,
        "pass_percentage": pass_percentage,
        "fail_percentage": fail_percentage,
    }

    return render(
        request,
        "gradebook/course_gradebook.html",
        context
    )

# =========================================================
# EXPORT GRADEBOOK TO EXCEL
# =========================================================

@login_required
def export_gradebook_excel(request, course_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can export the gradebook."
        )
        return redirect("student_dashboard")

    if request.user.is_staff or request.user.is_superuser:
        course = get_object_or_404(
            Course,
            id=course_id
        )
    else:
        course = get_object_or_404(
            Course,
            id=course_id,
            teacher=request.user
        )

    enrollments = Enrollment.objects.filter(
        course=course
    ).select_related(
        "student",
        "student__user"
    )

    quizzes = Quiz.objects.filter(
        course=course,
        status="published"
    )

    assignments = Assignment.objects.filter(
        course=course
    )

    presentations = Presentation.objects.filter(
        course=course,
        status="published"
    )

    quiz_max_marks = sum(
        (
            Decimal(str(quiz.total_marks or 0))
            for quiz in quizzes
        ),
        Decimal("0.00")
    )

    assignment_max_marks = sum(
        (
            Decimal(str(assignment.total_marks or 0))
            for assignment in assignments
        ),
        Decimal("0.00")
    )

    presentation_max_marks = sum(
        (
            Decimal(str(presentation.total_marks or 0))
            for presentation in presentations
        ),
        Decimal("0.00")
    )

    attendance_max_marks = Decimal("10.00")

    overall_max_marks = (
        quiz_max_marks
        + assignment_max_marks
        + presentation_max_marks
        + attendance_max_marks
    )

    gradebook_rows = []

    for enrollment in enrollments:
        student_profile = enrollment.student
        student_user = student_profile.user

        # Quiz marks
        quiz_attempts = QuizAttempt.objects.filter(
            student=student_user,
            quiz__course=course,
            quiz__status="published",
            is_submitted=True
        )

        quiz_marks = sum(
            (
                Decimal(str(attempt.score or 0))
                for attempt in quiz_attempts
            ),
            Decimal("0.00")
        )

        if quiz_marks > quiz_max_marks:
            quiz_marks = quiz_max_marks

        # Assignment marks
        assignment_submissions = (
            AssignmentSubmission.objects.filter(
                student=student_profile,
                assignment__course=course,
                checked=True
            )
        )

        assignment_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in assignment_submissions
            ),
            Decimal("0.00")
        )

        if assignment_marks > assignment_max_marks:
            assignment_marks = assignment_max_marks

        # Presentation marks
        presentation_submissions = (
            PresentationSubmission.objects.filter(
                student=student_user,
                presentation__course=course,
                presentation__status="published"
            )
        )

        presentation_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in presentation_submissions
            ),
            Decimal("0.00")
        )

        if presentation_marks > presentation_max_marks:
            presentation_marks = presentation_max_marks

        # Attendance
        attendance_records = AttendanceRecord.objects.filter(
            student=student_profile,
            session__course=course
        )

        total_attendance = attendance_records.count()

        present_count = attendance_records.filter(
            status="present"
        ).count()

        if total_attendance > 0:
            attendance_percentage = (
                Decimal(str(present_count))
                / Decimal(str(total_attendance))
            ) * Decimal("100")

            attendance_percentage = (
                attendance_percentage.quantize(
                    Decimal("0.01")
                )
            )

            attendance_marks = (
                attendance_percentage
                / Decimal("100")
            ) * attendance_max_marks

            attendance_marks = attendance_marks.quantize(
                Decimal("0.01")
            )
        else:
            attendance_percentage = Decimal("0.00")
            attendance_marks = Decimal("0.00")

        obtained_total = (
            quiz_marks
            + assignment_marks
            + presentation_marks
            + attendance_marks
        ).quantize(
            Decimal("0.01")
        )

        if overall_max_marks > 0:
            percentage = (
                obtained_total
                / overall_max_marks
            ) * Decimal("100")

            percentage = percentage.quantize(
                Decimal("0.01")
            )
        else:
            percentage = Decimal("0.00")

        grade = calculate_grade(percentage)

        status = (
            "Pass"
            if percentage >= Decimal("50.00")
            else "Fail"
        )

        student_name = (
            student_user.get_full_name()
            or student_user.username
        )

        gradebook_rows.append({
            "student_id": student_profile.student_id,
            "student_name": student_name,
            "quiz_marks": quiz_marks,
            "assignment_marks": assignment_marks,
            "presentation_marks": presentation_marks,
            "attendance_percentage": attendance_percentage,
            "attendance_marks": attendance_marks,
            "obtained_total": obtained_total,
            "percentage": percentage,
            "grade": grade,
            "status": status,
        })

    # Ranking
    gradebook_rows.sort(
        key=lambda row: (
            row["percentage"],
            row["obtained_total"]
        ),
        reverse=True
    )

    previous_percentage = None
    previous_total = None
    current_position = 0
    display_rank = 0

    for row in gradebook_rows:
        current_position += 1

        if (
            row["percentage"] != previous_percentage
            or row["obtained_total"] != previous_total
        ):
            display_rank = current_position

        row["rank"] = display_rank

        previous_percentage = row["percentage"]
        previous_total = row["obtained_total"]

    # Workbook create
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Gradebook"

    # Main title
    worksheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=13
    )

    title_cell = worksheet.cell(
        row=1,
        column=1,
        value="AI LMS COURSE GRADEBOOK"
    )

    title_cell.font = Font(
        bold=True,
        size=18
    )

    title_cell.alignment = Alignment(
        horizontal="center"
    )

    title_cell.fill = PatternFill(
        fill_type="solid",
        fgColor="0F2A6B"
    )

    title_cell.font = Font(
        bold=True,
        size=18,
        color="FFFFFF"
    )

    # Course details
    worksheet.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=13
    )

    worksheet.cell(
        row=2,
        column=1,
        value=(
            f"Course: {course.code} - {course.title} | "
            f"Semester: {course.semester}"
        )
    ).alignment = Alignment(
        horizontal="center"
    )

    headers = [
        "Rank",
        "Student ID",
        "Student Name",
        "Quiz Marks",
        "Assignment Marks",
        "Presentation Marks",
        "Attendance %",
        "Attendance Marks",
        "Obtained Total",
        "Maximum Marks",
        "Percentage",
        "Grade",
        "Status",
    ]

    header_row = 4

    for column_number, header in enumerate(
        headers,
        start=1
    ):
        cell = worksheet.cell(
            row=header_row,
            column=column_number,
            value=header
        )

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="2563EB"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # Student data
    for row_number, row in enumerate(
        gradebook_rows,
        start=5
    ):
        values = [
            row["rank"],
            row["student_id"],
            row["student_name"],
            float(row["quiz_marks"]),
            float(row["assignment_marks"]),
            float(row["presentation_marks"]),
            float(row["attendance_percentage"]),
            float(row["attendance_marks"]),
            float(row["obtained_total"]),
            float(overall_max_marks),
            float(row["percentage"]),
            row["grade"],
            row["status"],
        ]

        for column_number, value in enumerate(
            values,
            start=1
        ):
            cell = worksheet.cell(
                row=row_number,
                column=column_number,
                value=value
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )

        status_cell = worksheet.cell(
            row=row_number,
            column=13
        )

        if row["status"] == "Pass":
            status_cell.fill = PatternFill(
                fill_type="solid",
                fgColor="DCFCE7"
            )
        else:
            status_cell.fill = PatternFill(
                fill_type="solid",
                fgColor="FEE2E2"
            )

    # Column widths
    column_widths = {
        1: 10,
        2: 18,
        3: 28,
        4: 14,
        5: 18,
        6: 19,
        7: 15,
        8: 17,
        9: 16,
        10: 17,
        11: 14,
        12: 11,
        13: 12,
    }

    for column_number, width in column_widths.items():
        worksheet.column_dimensions[
            get_column_letter(column_number)
        ].width = width

    worksheet.freeze_panes = "A5"

    worksheet.auto_filter.ref = (
        f"A4:M{max(4, len(gradebook_rows) + 4)}"
    )

    # Response
    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    response["Content-Disposition"] = (
        f'attachment; filename="'
        f'{course.code}_gradebook.xlsx"'
    )

    workbook.save(response)

    return response

# =========================================================
# EXPORT GRADEBOOK TO PDF
# =========================================================

@login_required
def export_gradebook_pdf(request, course_id):
    if not is_teacher(request.user):
        messages.error(
            request,
            "Only teachers can export the gradebook."
        )
        return redirect("student_dashboard")

    if request.user.is_staff or request.user.is_superuser:
        course = get_object_or_404(
            Course,
            id=course_id
        )
    else:
        course = get_object_or_404(
            Course,
            id=course_id,
            teacher=request.user
        )

    enrollments = Enrollment.objects.filter(
        course=course
    ).select_related(
        "student",
        "student__user"
    )

    quizzes = Quiz.objects.filter(
        course=course,
        status="published"
    )

    assignments = Assignment.objects.filter(
        course=course
    )

    presentations = Presentation.objects.filter(
        course=course,
        status="published"
    )

    quiz_max_marks = sum(
        (
            Decimal(str(quiz.total_marks or 0))
            for quiz in quizzes
        ),
        Decimal("0.00")
    )

    assignment_max_marks = sum(
        (
            Decimal(str(assignment.total_marks or 0))
            for assignment in assignments
        ),
        Decimal("0.00")
    )

    presentation_max_marks = sum(
        (
            Decimal(str(presentation.total_marks or 0))
            for presentation in presentations
        ),
        Decimal("0.00")
    )

    attendance_max_marks = Decimal("10.00")

    overall_max_marks = (
        quiz_max_marks
        + assignment_max_marks
        + presentation_max_marks
        + attendance_max_marks
    )

    rows = []

    for enrollment in enrollments:
        student_profile = enrollment.student
        student_user = student_profile.user

        quiz_marks = sum(
            (
                Decimal(str(attempt.score or 0))
                for attempt in QuizAttempt.objects.filter(
                    student=student_user,
                    quiz__course=course,
                    quiz__status="published",
                    is_submitted=True
                )
            ),
            Decimal("0.00")
        )

        if quiz_marks > quiz_max_marks:
            quiz_marks = quiz_max_marks

        assignment_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in AssignmentSubmission.objects.filter(
                    student=student_profile,
                    assignment__course=course,
                    checked=True
                )
            ),
            Decimal("0.00")
        )

        if assignment_marks > assignment_max_marks:
            assignment_marks = assignment_max_marks

        presentation_marks = sum(
            (
                Decimal(str(submission.marks or 0))
                for submission in PresentationSubmission.objects.filter(
                    student=student_user,
                    presentation__course=course,
                    presentation__status="published"
                )
            ),
            Decimal("0.00")
        )

        if presentation_marks > presentation_max_marks:
            presentation_marks = presentation_max_marks

        attendance_records = AttendanceRecord.objects.filter(
            student=student_profile,
            session__course=course
        )

        total_attendance = attendance_records.count()

        present_count = attendance_records.filter(
            status="present"
        ).count()

        if total_attendance > 0:
            attendance_percentage = (
                Decimal(str(present_count))
                / Decimal(str(total_attendance))
            ) * Decimal("100")

            attendance_percentage = attendance_percentage.quantize(
                Decimal("0.01")
            )

            attendance_marks = (
                attendance_percentage
                / Decimal("100")
            ) * attendance_max_marks

            attendance_marks = attendance_marks.quantize(
                Decimal("0.01")
            )
        else:
            attendance_percentage = Decimal("0.00")
            attendance_marks = Decimal("0.00")

        obtained_total = (
            quiz_marks
            + assignment_marks
            + presentation_marks
            + attendance_marks
        ).quantize(
            Decimal("0.01")
        )

        if overall_max_marks > 0:
            percentage = (
                obtained_total
                / overall_max_marks
            ) * Decimal("100")

            percentage = percentage.quantize(
                Decimal("0.01")
            )
        else:
            percentage = Decimal("0.00")

        grade = calculate_grade(percentage)

        status = (
            "Pass"
            if percentage >= Decimal("50.00")
            else "Fail"
        )

        student_name = (
            student_user.get_full_name()
            or student_user.username
        )

        rows.append({
            "student_id": student_profile.student_id,
            "student_name": student_name,
            "quiz_marks": quiz_marks,
            "assignment_marks": assignment_marks,
            "presentation_marks": presentation_marks,
            "attendance_percentage": attendance_percentage,
            "attendance_marks": attendance_marks,
            "obtained_total": obtained_total,
            "percentage": percentage,
            "grade": grade,
            "status": status,
        })

    rows.sort(
        key=lambda row: (
            row["percentage"],
            row["obtained_total"]
        ),
        reverse=True
    )

    previous_percentage = None
    previous_total = None
    current_position = 0
    display_rank = 0

    for row in rows:
        current_position += 1

        if (
            row["percentage"] != previous_percentage
            or row["obtained_total"] != previous_total
        ):
            display_rank = current_position

        row["rank"] = display_rank

        previous_percentage = row["percentage"]
        previous_total = row["obtained_total"]

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title=f"{course.code} Gradebook",
        author="AI LMS",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "GradebookTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "GradebookSubtitle",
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
            "COURSE GRADEBOOK REPORT",
            title_style
        )
    )

    story.append(
        Paragraph(
            (
                f"{course.code} - {course.title} | "
                f"Semester {course.semester}"
            ),
            subtitle_style
        )
    )

    story.append(
        Spacer(
            1,
            7 * mm
        )
    )

    table_data = [
        [
            "Rank",
            "Student ID",
            "Student Name",
            "Quiz",
            "Assignment",
            "Presentation",
            "Attendance",
            "Total",
            "Percentage",
            "Grade",
            "Status",
        ]
    ]

    for row in rows:
        table_data.append([
            str(row["rank"]),
            row["student_id"],
            row["student_name"],
            (
                f"{row['quiz_marks']} / "
                f"{quiz_max_marks}"
            ),
            (
                f"{row['assignment_marks']} / "
                f"{assignment_max_marks}"
            ),
            (
                f"{row['presentation_marks']} / "
                f"{presentation_max_marks}"
            ),
            (
                f"{row['attendance_percentage']}% "
                f"({row['attendance_marks']} / "
                f"{attendance_max_marks})"
            ),
            (
                f"{row['obtained_total']} / "
                f"{overall_max_marks}"
            ),
            f"{row['percentage']}%",
            row["grade"],
            row["status"],
        ])

    gradebook_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[
            13 * mm,
            27 * mm,
            40 * mm,
            24 * mm,
            27 * mm,
            30 * mm,
            34 * mm,
            27 * mm,
            25 * mm,
            18 * mm,
            20 * mm,
        ]
    )

    gradebook_table.setStyle(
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
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                5
            ),
        ])
    )

    story.append(gradebook_table)
    story.append(Spacer(1, 8 * mm))

    if rows:
        topper = rows[0]
        class_average = round(
            sum(
                float(row["percentage"])
                for row in rows
            ) / len(rows),
            2
        )
    else:
        topper = None
        class_average = 0

    pass_count = sum(
        1
        for row in rows
        if row["status"] == "Pass"
    )

    fail_count = sum(
        1
        for row in rows
        if row["status"] == "Fail"
    )

    summary_data = [
        [
            "Total Students",
            str(len(rows)),
            "Class Average",
            f"{class_average}%",
        ],
        [
            "Passed",
            str(pass_count),
            "Failed",
            str(fail_count),
        ],
        [
            "Highest Marks",
            (
                f"{topper['obtained_total']} / "
                f"{overall_max_marks}"
                if topper
                else "0"
            ),
            "Topper",
            (
                topper["student_name"]
                if topper
                else "—"
            ),
        ],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[
            38 * mm,
            45 * mm,
            38 * mm,
            55 * mm,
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
            "Class Summary",
            styles["Heading2"]
        )
    )

    story.append(summary_table)

    document.build(story)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="'
        f'{course.code}_gradebook.pdf"'
    )

    return response