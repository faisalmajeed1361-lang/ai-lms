from django.urls import path
from . import views

urlpatterns = [
    path(
        "course/<int:course_id>/",
        views.course_gradebook,
        name="course_gradebook"
    ),

    path(
        "course/<int:course_id>/export-excel/",
        views.export_gradebook_excel,
        name="export_gradebook_excel"
    ),

    path(
        "course/<int:course_id>/export-pdf/",
        views.export_gradebook_pdf,
        name="export_gradebook_pdf"
    ),
]