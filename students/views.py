from io import BytesIO

import qrcode
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .models import StudentIdentityCard, StudentProfile


def _admin_user(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or user.role == "admin"
    )


def _student_profile_for_user(user):
    try:
        return (
            StudentProfile.objects
            .select_related(
                "user",
                "user__institution",
            )
            .get(user=user)
        )
    except StudentProfile.DoesNotExist as error:
        raise Http404(
            "Is user ke liye Student Profile available nahi hai."
        ) from error


@login_required
def student_identity_card(request):
    """
    Student sirf apna admin-issued identity card dekh aur print kar sakta hai.
    Is view se card create nahi hota.
    """
    if request.user.role != "student":
        raise Http404("Student identity card sirf student account ke liye hai.")

    student = _student_profile_for_user(request.user)

    card = (
        StudentIdentityCard.objects
        .select_related(
            "student",
            "student__user",
            "student__user__institution",
        )
        .filter(
            student=student,
            is_active=True,
        )
        .first()
    )

    return render(
        request,
        "students/student_identity_card.html",
        {
            "student": student,
            "card": card,
            "active_page": "identity_card",
        },
    )


@require_GET
def student_identity_card_qr(request, token):
    """Official verification URL ko PNG QR code mein return karta hai."""
    card = get_object_or_404(
        StudentIdentityCard,
        verification_token=token,
    )

    verification_url = request.build_absolute_uri(
        reverse(
            "student_identity_card_verify",
            kwargs={"token": card.verification_token},
        )
    )

    qr_image = qrcode.make(verification_url)
    image_buffer = BytesIO()
    qr_image.save(image_buffer, format="PNG")

    return HttpResponse(
        image_buffer.getvalue(),
        content_type="image/png",
    )


@require_GET
def student_identity_card_verify(request, token):
    """
    Public gate-verification page.
    Login required nahi hai, kyun ke gate scanner QR se is page ko open karega.
    """
    card = get_object_or_404(
        StudentIdentityCard.objects.select_related(
            "student",
            "student__user",
            "student__user__institution",
        ),
        verification_token=token,
    )

    return render(
        request,
        "students/student_identity_card_verify.html",
        {
            "card": card,
            "student": card.student,
            "institution": card.institution,
        },
    )


@user_passes_test(_admin_user)
def admin_student_identity_cards(request):
    """
    Administration portal ka read-only overview.
    Issue, disable aur re-issue Django Admin se kiya jayega.
    """
    cards = (
        StudentIdentityCard.objects
        .select_related(
            "student",
            "student__user",
            "student__user__institution",
            "issued_by",
        )
        .order_by("student__student_id")
    )

    return render(
        request,
        "students/admin_student_identity_cards.html",
        {
            "cards": cards,
        },
    )