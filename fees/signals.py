from datetime import timedelta

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from courses.models import Enrollment

from .models import FeeVoucher


@receiver(post_save, sender=Enrollment)
def create_fee_voucher_after_enrollment(
    sender,
    instance,
    created,
    **kwargs
):
    """
    Jab student course mein enroll hoga,
    us course ke semester ka voucher automatic create hoga.
    """

    if not created:
        return

    student = instance.student
    course = instance.course

    try:
        semester_number = int(course.semester)
    except (TypeError, ValueError):
        semester_number = 1

    FeeVoucher.objects.get_or_create(
        student=student,
        semester=semester_number,
        defaults={
            "issue_date": timezone.localdate(),
            "due_date": (
                timezone.localdate()
                + timedelta(days=30)
            ),
            "status": "Pending",

            "semester_fee": 2000,
            "registration_fee": 1000,
            "exam_fee": 1000,
            "tuition_fee": 500,
            "library_fee": 500,

            "bank_name": "Meezan Bank",
            "branch_name": "Khanpur Branch",
            "account_title": (
                "AI Learning Management System"
            ),
            "account_number": "000000000000",
        }
    )