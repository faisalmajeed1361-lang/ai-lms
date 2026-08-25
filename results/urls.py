from django.urls import path
from . import views


urlpatterns = [
    path(
        "upload/",
        views.upload_result,
        name="upload_result"
    ),

    path(
        "student/",
        views.student_results,
        name="student_results"
    ),

    path(
        "transcript/",
        views.student_transcript,
        name="student_transcript"
    ),

    path(
        "transcript/pdf/",
        views.student_transcript_pdf,
        name="student_transcript_pdf"
    ),
]