from django.urls import path

from . import views


urlpatterns = [
    path(
        "identity-card/",
        views.student_identity_card,
        name="student_identity_card",
    ),
    path(
        "verify/<uuid:token>/",
        views.student_identity_card_verify,
        name="student_identity_card_verify",
    ),
    path(
        "identity-card/qr/<uuid:token>/",
        views.student_identity_card_qr,
        name="student_identity_card_qr",
    ),
    path(
        "admin/identity-cards/",
        views.admin_student_identity_cards,
        name="admin_student_identity_cards",
    ),
]