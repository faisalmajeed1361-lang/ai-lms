from django.urls import path

from . import views


urlpatterns = [
    path(
        "admin/setup/",
        views.exam_setup,
        name="exam_setup",
    ),
    path(
        "admin/date-sheet/<int:exam_id>/",
        views.exam_date_sheet,
        name="exam_date_sheet",
    ),
    path(
        "admin/result-approval/",
        views.admin_result_approval,
        name="admin_result_approval",
    ),
    path(
        "admin/result-approval/<int:subject_id>/",
        views.admin_review_exam_marks,
        name="admin_review_exam_marks",
    ),
    path(
        "admin/result-approval/<int:subject_id>/approve/",
        views.approve_exam_marks,
        name="approve_exam_marks",
    ),
    path(
        "admin/result-approval/<int:subject_id>/publish/",
        views.publish_exam_results,
        name="publish_exam_results",
    ),
    path(
        "admin/class-result-sheet/",
        views.admin_class_result_sheet,
        name="admin_class_result_sheet",
    ),
    path(
    "admin/audit-log/",
    views.admin_exam_audit_log,
    name="admin_exam_audit_log",
),
    # Admin Roll Number Slips
    path(
        "admin/roll-number-slips/",
        views.admin_roll_number_slips,
        name="admin_roll_number_slips",
    ),

    # Teacher Marks
    path(
        "teacher/marks/",
        views.teacher_exam_list,
        name="teacher_exam_list",
    ),
    path(
        "teacher/marks/<int:subject_id>/",
        views.enter_exam_marks,
        name="enter_exam_marks",
    ),
    path(
        "teacher/marks/<int:subject_id>/download-csv/",
        views.download_exam_marks_csv,
        name="download_exam_marks_csv",
    ),
    path(
        "teacher/marks/<int:subject_id>/import-csv/",
        views.import_exam_marks_csv,
        name="import_exam_marks_csv",
    ),
    path(
        "teacher/marks/<int:subject_id>/submit/",
        views.submit_exam_marks,
        name="submit_exam_marks",
    ),

    # Teacher Exam Attendance
    path(
        "teacher/exam-attendance/",
        views.teacher_exam_attendance_list,
        name="teacher_exam_attendance_list",
    ),
    path(
        "teacher/exam-attendance/<int:subject_id>/",
        views.mark_exam_attendance,
        name="mark_exam_attendance",
    ),

    # Student Date Sheet
    path(
        "student/date-sheet/",
        views.student_date_sheet,
        name="student_date_sheet",
    ),

    # Student Roll Number Slips
    path(
    "student/roll-number-slips/",
    views.student_roll_number_slips,
    name="student_roll_number_slips",
),
    path(
        "student/roll-number-slips/<int:slip_id>/",
        views.student_roll_number_slip,
        name="student_roll_number_slip",
    ),

    # Student Results
    path(
        "student/results/",
        views.student_published_results,
        name="student_published_results",
    ),
    path(
        "student/results/<int:exam_id>/",
        views.student_result_card,
        name="student_result_card",
    ),
    path(
        "student/results/<int:exam_id>/pdf/",
        views.student_result_pdf,
        name="student_result_pdf",
    ),
    path(
        "student/transcript/",
        views.student_transcript,
        name="student_transcript",
    ),

    # Rechecking
    path(
        "student/rechecking/",
        views.student_rechecking_requests,
        name="student_rechecking_requests",
    ),
    path(
        "admin/rechecking/",
        views.admin_rechecking_requests,
        name="admin_rechecking_requests",
    ),
    path(
        "admin/rechecking/<int:request_id>/",
        views.review_rechecking_request,
        name="review_rechecking_request",
    ),
]