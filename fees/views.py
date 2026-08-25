import csv

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from io import BytesIO
from urllib.parse import urlencode

from accounts.decorators import admin_required
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

from students.models import StudentProfile

from .models import (
    FeeHead,
    FeeLedgerEntry,
    FeePayment,
    FeeVoucher,
    VoucherFeeItem,
    StudentCardFeeAccount,
)


MONEY_ZERO = Decimal("0.00")
LATE_FEE_PER_DAY = Decimal("50.00")
LATE_FEE_TITLE = "Late Payment Fine"
MAX_PROOF_SIZE = 5 * 1024 * 1024
STUDENT_CARD_FEE_CODE = "student-identity-card-fee"
STUDENT_CARD_FEE_AMOUNT = Decimal("500.00")
STUDENT_CARD_FEE_TITLE = "Student Identity Card Fee"
STUDENT_CARD_FEE_DUE_DAYS = 1

ALLOWED_PROOF_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}


def get_logged_in_student(user):
    return get_object_or_404(
        StudentProfile.objects.select_related("user"),
        user=user,
    )


def get_latest_student_voucher(student):
    return (
        FeeVoucher.objects
        .filter(
            student=student,
            voucher_type="semester",
        )
        .order_by(
            "-academic_year",
            "-semester",
            "-created_at",
        )
        .first()
    )


def _get_student_card_fee_head():
    fee_head, _ = FeeHead.objects.get_or_create(
        code=STUDENT_CARD_FEE_CODE,
        defaults={
            "name": STUDENT_CARD_FEE_TITLE,
            "default_amount": STUDENT_CARD_FEE_AMOUNT,
            "item_type": "charge",
            "is_mandatory": True,
            "is_refundable": False,
            "is_active": True,
            "display_order": 1,
            "description": (
                "One-time permanent student identity card fee."
            ),
        },
    )

    changes = []

    if fee_head.name != STUDENT_CARD_FEE_TITLE:
        fee_head.name = STUDENT_CARD_FEE_TITLE
        changes.append("name")

    if fee_head.default_amount != STUDENT_CARD_FEE_AMOUNT:
        fee_head.default_amount = STUDENT_CARD_FEE_AMOUNT
        changes.append("default_amount")

    if fee_head.item_type != "charge":
        fee_head.item_type = "charge"
        changes.append("item_type")

    if not fee_head.is_mandatory:
        fee_head.is_mandatory = True
        changes.append("is_mandatory")

    if not fee_head.is_active:
        fee_head.is_active = True
        changes.append("is_active")

    if changes:
        changes.append("updated_at")
        fee_head.save(
            update_fields=changes,
        )

    return fee_head


def get_student_card_fee_voucher(student):
    """
    Har student ka aik permanent card-fee account hota hai.

    Pending unpaid voucher ki due date guzar jaye to woh
    Overdue ho jata hai aur aglay din naya voucher generate hota hai.

    Har generated voucher ka unique voucher number hota hai,
    is liye blank-voucher duplicate error nahi aayega.
    """

    account, _ = (
        StudentCardFeeAccount.objects
        .get_or_create(
            student=student,
            defaults={
                "amount": STUDENT_CARD_FEE_AMOUNT,
                "status": "Pending",
            },
        )
    )

    if account.status == "Paid":
        paid_voucher = account.paid_voucher

        if paid_voucher is None:
            paid_voucher = (
                FeeVoucher.objects
                .filter(
                    student=student,
                    voucher_type="student_card",
                    status="Paid",
                )
                .order_by(
                    "-updated_at",
                    "-created_at",
                )
                .first()
            )

        return account, paid_voucher

    pending_payment = (
        FeePayment.objects
        .select_related("voucher")
        .filter(
            voucher__student=student,
            voucher__voucher_type="student_card",
            status="Pending",
        )
        .order_by("-paid_at")
        .first()
    )

    if pending_payment is not None:
        return account, pending_payment.voucher

    today = timezone.localdate()

    FeeVoucher.objects.filter(
        student=student,
        voucher_type="student_card",
        status="Pending",
        due_date__lt=today,
    ).update(
        status="Overdue",
    )

    due_date = today + timedelta(
        days=STUDENT_CARD_FEE_DUE_DAYS - 1,
    )

    voucher_number = (
        f"SC-{today:%Y%m%d}-"
        f"{student.student_id}"
    )

    voucher, created = (
        FeeVoucher.objects
        .get_or_create(
            student=student,
            voucher_type="student_card",
            issue_date=today,
            defaults={
                "voucher_no": voucher_number,
                "semester": 0,
                "due_date": due_date,
                "status": "Pending",
                "uses_dynamic_fee_heads": True,
                "total_amount": account.amount,
            },
        )
    )

    if not voucher.voucher_no:
        voucher.voucher_no = voucher_number

        voucher.save(
            update_fields=(
                "voucher_no",
                "updated_at",
            ),
        )

    if created:
        fee_head = _get_student_card_fee_head()

        VoucherFeeItem.objects.create(
            voucher=voucher,
            fee_head=fee_head,
            title=STUDENT_CARD_FEE_TITLE,
            item_type="charge",
            amount=account.amount,
            is_refundable=False,
            notes=(
                "One-time student identity card fee. "
                "Physical card administration office issue karega."
            ),
            display_order=1,
        )

    return account, voucher

def _is_fee_admin(user):
    return bool(
        user.is_authenticated
        and (
            user.is_superuser
            or getattr(user, "role", None) == "admin"
        )
    )


def fee_admin_required(view_function):
    @wraps(view_function)
    @login_required
    def wrapped_view(request, *args, **kwargs):
        if not _is_fee_admin(request.user):
            return HttpResponseForbidden(
                "Aap ko fee administration ki permission nahi hai."
            )

        return view_function(request, *args, **kwargs)

    return wrapped_view


def _parse_decimal(value, default=MONEY_ZERO):
    try:
        amount = Decimal(str(value))
    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ):
        return default

    return max(MONEY_ZERO, amount)


def _money(value):
    return f"{Decimal(value or 0):,.2f}"


def _student_name(student):
    return (
        student.user.get_full_name()
        or student.user.username
    )


def _payment_for_voucher(voucher):
    return (
        voucher.payments
        .select_related("verified_by")
        .order_by("-paid_at")
        .first()
    )


def _create_payment_ledger_entries(payment):
    """Verified payment ki balanced bank/receivable ledger entries banata hai."""

    if payment.status != "Verified":
        return

    amount = Decimal(payment.voucher.total_amount or MONEY_ZERO)

    if amount <= MONEY_ZERO:
        return

    description = (
        f"Fee payment {payment.transaction_id} for "
        f"{payment.voucher.voucher_no}"
    )

    FeeLedgerEntry.objects.get_or_create(
        payment=payment,
        entry_type="bank_debit",
        defaults={
            "voucher": payment.voucher,
            "entry_date": payment.reviewed_at or timezone.now(),
            "description": description,
            "debit_amount": amount,
            "credit_amount": MONEY_ZERO,
        },
    )

    FeeLedgerEntry.objects.get_or_create(
        payment=payment,
        entry_type="receivable_credit",
        defaults={
            "voucher": payment.voucher,
            "entry_date": payment.reviewed_at or timezone.now(),
            "description": description,
            "debit_amount": MONEY_ZERO,
            "credit_amount": amount,
        },
    )


def _is_deduction(item_type):
    item_type = str(item_type or "").lower()

    return (
        "discount" in item_type
        or "scholar" in item_type
        or "refund" in item_type
    )


def _apply_automatic_late_fee(voucher):
    """
    Dynamic voucher ki due date ke aglay din se Rs. 50 per day
    automatic late fee add ya update karta hai.
    Paid voucher par kabhi fine add nahi hota.
    """

    if (
        voucher.voucher_type == "student_card"
        or not voucher.uses_dynamic_fee_heads
        or voucher.status == "Paid"
        or not voucher.due_date
    ):
        return voucher

    today = timezone.localdate()

    if today <= voucher.due_date:
        return voucher

    overdue_days = (today - voucher.due_date).days
    fine_amount = LATE_FEE_PER_DAY * overdue_days

    with transaction.atomic():
        locked_voucher = (
            FeeVoucher.objects
            .select_for_update()
            .get(pk=voucher.pk)
        )

        if locked_voucher.status == "Paid":
            return locked_voucher

        late_fee_head = (
            FeeHead.objects
            .filter(
                item_type="fine",
                is_active=True,
                name__iexact=LATE_FEE_TITLE,
            )
            .first()
        )

        if late_fee_head is None:
            late_fee_head = FeeHead.objects.create(
                name=LATE_FEE_TITLE,
                code="late-payment-fine",
                default_amount=MONEY_ZERO,
                item_type="fine",
                is_mandatory=False,
                is_refundable=False,
                is_active=True,
                display_order=90,
                description=(
                    "Automatic overdue fine: Rs. 50 per day."
                ),
            )

        late_fee_item = (
            locked_voucher.fee_items
            .filter(
                item_type="fine",
                title__iexact=LATE_FEE_TITLE,
            )
            .first()
        )

        notes = (
            f"Rs. 50 per day × {overdue_days} overdue day(s)."
        )

        if late_fee_item is None:
            VoucherFeeItem.objects.create(
                voucher=locked_voucher,
                fee_head=late_fee_head,
                title=LATE_FEE_TITLE,
                item_type="fine",
                amount=fine_amount,
                is_refundable=False,
                notes=notes,
                display_order=90,
            )
        elif late_fee_item.amount != fine_amount:
            late_fee_item.amount = fine_amount
            late_fee_item.notes = notes
            late_fee_item.save(
                update_fields=(
                    "amount",
                    "notes",
                    "updated_at",
                )
            )

        if locked_voucher.status != "Overdue":
            locked_voucher.status = "Overdue"
            locked_voucher.save(
                update_fields=(
                    "status",
                    "updated_at",
                )
            )

    return FeeVoucher.objects.get(pk=voucher.pk)


def _fee_rows_for_voucher(voucher):
    """
    Dynamic fee items ko student voucher aur PDF ke liye
    ek common format me return karta hai.
    """

    dynamic_items = (
        voucher.fee_items
        .select_related("fee_head")
        .order_by("display_order", "id")
    )

    if dynamic_items.exists():
        rows = []

        for item in dynamic_items:
            amount = Decimal(item.amount or 0)

            rows.append(
                {
                    "title": item.title,
                    "amount": amount,
                    "item_type": item.item_type,
                    "is_deduction": _is_deduction(
                        item.item_type
                    ),
                    "amount_display": _money(amount),
                }
            )

        return rows

    legacy_rows = [
        ("Semester Fee", voucher.semester_fee),
        ("Registration Fee", voucher.registration_fee),
        ("Exam Fee", voucher.exam_fee),
        ("Tuition Fee", voucher.tuition_fee),
        ("Library Fee", voucher.library_fee),
    ]

    return [
        {
            "title": title,
            "amount": Decimal(amount or 0),
            "item_type": "regular",
            "is_deduction": False,
            "amount_display": _money(amount),
        }
        for title, amount in legacy_rows
    ]


# ============================================================
# Student Fee Voucher
# ============================================================

@login_required
def fee_voucher(request):
    student = get_logged_in_student(request.user)
    voucher = get_latest_student_voucher(student)

    if voucher is None:
        messages.info(
            request,
            "Aap ka fee voucher abhi generate nahi hua.",
        )
        return redirect("student_dashboard")

    voucher = _apply_automatic_late_fee(voucher)

    latest_payment = _payment_for_voucher(voucher)

    return render(
        request,
        "fees/fee_voucher.html",
        {
            "student": student,
            "voucher": voucher,
            "latest_payment": latest_payment,
            "fee_rows": _fee_rows_for_voucher(voucher),
        },
    )
@login_required
def student_card_fee_voucher(request):
    student = get_logged_in_student(
        request.user
    )

    account, voucher = get_student_card_fee_voucher(
        student
    )

    if voucher is None:
        messages.error(
            request,
            "Student card fee voucher load nahi ho saka.",
        )
        return redirect(
            "student_dashboard"
        )

    latest_payment = _payment_for_voucher(
        voucher
    )

    return render(
        request,
        "fees/fee_voucher.html",
        {
            "student": student,
            "voucher": voucher,
            "latest_payment": latest_payment,
            "fee_rows": _fee_rows_for_voucher(
                voucher
            ),
            "is_student_card_fee": True,
            "student_card_fee_account": account,
        },
    )

# ============================================================
# Student Payment Submission
# ============================================================

@login_required
def pay_fee(request):
    student = get_logged_in_student(
        request.user,
    )

    is_student_card_fee = (
        request.GET.get("voucher_type")
        == "student_card"
    )

    if is_student_card_fee:
        card_account, voucher = get_student_card_fee_voucher(
            student,
        )
        redirect_name = "student_card_fee_voucher"

        if card_account.status == "Paid":
            messages.info(
                request,
                "Student card fee pehle hi verified aur paid hai.",
            )
            return redirect(redirect_name)
    else:
        voucher = get_latest_student_voucher(
            student,
        )
        redirect_name = "fee_voucher"

    if voucher is None:
        messages.error(
            request,
            "Fee voucher nahi mila.",
        )
        return redirect("student_dashboard")

    if voucher.voucher_type == "semester":
        voucher = _apply_automatic_late_fee(
            voucher,
        )

    verified_payment = (
        voucher.payments
        .filter(status="Verified")
        .order_by("-reviewed_at", "-paid_at")
        .first()
    )

    if voucher.status == "Paid" or verified_payment:
        messages.info(
            request,
            "Yeh voucher pehle hi paid hai.",
        )
        return redirect(
            "fee_receipt",
            voucher_id=voucher.id,
        )

    pending_payment = (
        voucher.payments
        .filter(status="Pending")
        .order_by("-paid_at")
        .first()
    )

    if request.method == "POST":
        if pending_payment:
            messages.info(
                request,
                "Aap ki payment request admin review mein hai.",
            )
            return redirect(redirect_name)

        transaction_id = " ".join(
            request.POST.get(
                "transaction_id",
                "",
            ).split()
        )
        payment_proof = request.FILES.get(
            "payment_proof",
        )
        remarks = request.POST.get(
            "remarks",
            "",
        ).strip()
        errors = []

        if len(transaction_id) < 5:
            errors.append(
                "Transaction ID kam az kam 5 characters ka hona chahiye."
            )

        if payment_proof is None:
            errors.append(
                "Payment proof image upload karein."
            )
        else:
            content_type = getattr(
                payment_proof,
                "content_type",
                "",
            )

            if payment_proof.size > MAX_PROOF_SIZE:
                errors.append(
                    "Payment proof 5 MB se chhota hona chahiye."
                )

            if content_type not in ALLOWED_PROOF_TYPES:
                errors.append(
                    "Sirf JPG, PNG ya WEBP image upload karein."
                )

        if FeePayment.objects.filter(
            transaction_id__iexact=transaction_id,
        ).exists():
            errors.append(
                "Yeh transaction ID pehle use ho chuki hai."
            )

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            try:
                with transaction.atomic():
                    FeePayment.objects.create(
                        voucher=voucher,
                        payment_method="Bank Transfer",
                        transaction_id=transaction_id,
                        payment_proof=payment_proof,
                        remarks=remarks,
                        status="Pending",
                    )

                messages.success(
                    request,
                    (
                        f"Payment {transaction_id} submit ho gayi. "
                        "Admin verification pending hai."
                    ),
                )
                return redirect(redirect_name)

            except IntegrityError:
                messages.error(
                    request,
                    "Transaction ID duplicate hai.",
                )

    return render(
        request,
        "fees/pay_fee.html",
        {
            "student": student,
            "voucher": voucher,
            "pending_payment": pending_payment,
            "latest_payment": _payment_for_voucher(
                voucher,
            ),
            "is_student_card_fee": is_student_card_fee,
        },
    )


# ============================================================
# Voucher PDF
# ============================================================

def _draw_voucher_copy(
    pdf,
    voucher,
    student,
    label,
    x,
    y,
    width,
    height,
):
    navy = colors.HexColor("#0B2463")
    blue = colors.HexColor("#174A9B")
    gold = colors.HexColor("#D9A51D")
    pale_blue = colors.HexColor("#F1F5FB")
    pale_gold = colors.HexColor("#FFF7DB")
    border = colors.HexColor("#B8C8E3")
    ink = colors.HexColor("#102044")

    content_x = x + 12
    content_width = width - 24

    pdf.setStrokeColor(gold)
    pdf.setLineWidth(1.2)
    pdf.roundRect(
        x,
        y,
        width,
        height,
        10,
        fill=0,
        stroke=1,
    )

    header_height = 92
    header_y = y + height - header_height

    pdf.setFillColor(navy)
    pdf.roundRect(
        x,
        header_y,
        width,
        header_height,
        9,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(blue)
    pdf.rect(
        x + width * 0.72,
        header_y,
        width * 0.28,
        header_height,
        fill=1,
        stroke=0,
    )

    pdf.setStrokeColor(gold)
    pdf.setLineWidth(3)
    pdf.line(
        x,
        header_y,
        x + width,
        header_y,
    )

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(
        x + 14,
        header_y + 58,
        "AI LMS",
    )

    pdf.setFont("Helvetica", 6.3)
    pdf.drawString(
        x + 14,
        header_y + 43,
        "ARTIFICIAL INTELLIGENCE LEARNING MANAGEMENT SYSTEM",
    )

    pdf.setFont("Helvetica-Bold", 10.5)
    pdf.drawString(
        x + 14,
        header_y + 22,
        "FEE VOUCHER",
    )

    pdf.setFillColor(gold)
    pdf.setFont("Helvetica-Bold", 7.5)
    pdf.drawRightString(
        x + width - 14,
        header_y + 60,
        label,
    )

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 6.5)
    pdf.drawRightString(
        x + width - 14,
        header_y + 43,
        voucher.voucher_no,
    )

    cursor = header_y - 12

    pdf.setFillColor(pale_gold)
    pdf.setStrokeColor(gold)
    pdf.roundRect(
        content_x,
        cursor - 28,
        content_width,
        28,
        5,
        fill=1,
        stroke=1,
    )

    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 6.5)
    pdf.drawString(
        content_x + 9,
        cursor - 17,
        "VOUCHER NO.",
    )

    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawRightString(
        content_x + content_width - 9,
        cursor - 17,
        voucher.voucher_no,
    )

    cursor -= 39

    info_height = 78

    pdf.setFillColor(pale_blue)
    pdf.setStrokeColor(border)
    pdf.roundRect(
        content_x,
        cursor - info_height,
        content_width,
        info_height,
        6,
        fill=1,
        stroke=1,
    )

    student_name = _student_name(student)

    info = (
        (
            "STUDENT NAME",
            student_name,
            content_x + 9,
            cursor - 18,
        ),
        (
            "STUDENT ID",
            student.student_id,
            content_x + content_width / 2 + 5,
            cursor - 18,
        ),
        (
            "SEMESTER / SESSION",
            (
                f"Semester {voucher.semester} - "
                f"{voucher.academic_session}"
            ),
            content_x + 9,
            cursor - 51,
        ),
        (
            "STATUS",
            voucher.status,
            content_x + content_width / 2 + 5,
            cursor - 51,
        ),
    )

    for title, value, text_x, text_y in info:
        pdf.setFillColor(colors.HexColor("#52668C"))
        pdf.setFont("Helvetica-Bold", 5.5)
        pdf.drawString(text_x, text_y, title)

        pdf.setFillColor(ink)
        pdf.setFont("Helvetica-Bold", 7)
        pdf.drawString(
            text_x,
            text_y - 11,
            str(value)[:32],
        )

    cursor -= info_height + 12

    pdf.setFillColor(navy)
    pdf.rect(
        content_x,
        cursor - 18,
        content_width,
        18,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 6)
    pdf.drawString(
        content_x + 8,
        cursor - 12,
        "FEE DETAILS",
    )

    pdf.drawRightString(
        content_x + content_width - 8,
        cursor - 12,
        "AMOUNT",
    )

    cursor -= 18

    fee_rows = _fee_rows_for_voucher(voucher)
    row_height = 13

    for index, row in enumerate(fee_rows):
        if index % 2:
            pdf.setFillColor(pale_blue)
            pdf.rect(
                content_x,
                cursor - row_height,
                content_width,
                row_height,
                fill=1,
                stroke=0,
            )

        amount_prefix = "- Rs." if row["is_deduction"] else "Rs."

        pdf.setFillColor(ink)
        pdf.setFont("Helvetica", 6.1)
        pdf.drawString(
            content_x + 8,
            cursor - 9,
            str(row["title"])[:31],
        )

        pdf.setFont("Helvetica-Bold", 6.1)
        pdf.drawRightString(
            content_x + content_width - 8,
            cursor - 9,
            f"{amount_prefix} {row['amount_display']}",
        )

        cursor -= row_height

    pdf.setStrokeColor(navy)
    pdf.setLineWidth(1)
    pdf.line(
        content_x,
        cursor,
        content_x + content_width,
        cursor,
    )

    pdf.setFillColor(pale_gold)
    pdf.rect(
        content_x,
        cursor - 22,
        content_width,
        22,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(
        content_x + 8,
        cursor - 15,
        "TOTAL PAYABLE",
    )

    pdf.drawRightString(
        content_x + content_width - 8,
        cursor - 15,
        f"Rs. {_money(voucher.total_amount)}",
    )

    cursor -= 34

    bank_height = 62

    pdf.setFillColor(pale_blue)
    pdf.setStrokeColor(gold)
    pdf.roundRect(
        content_x,
        cursor - bank_height,
        content_width,
        bank_height,
        6,
        fill=1,
        stroke=1,
    )

    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(
        content_x + 9,
        cursor - 15,
        "BANK DETAILS",
    )

    pdf.setFont("Helvetica", 5.7)
    pdf.drawString(
        content_x + 9,
        cursor - 31,
        f"Bank: {voucher.bank_name}",
    )

    pdf.drawString(
        content_x + 9,
        cursor - 43,
        f"Branch: {voucher.branch_name}",
    )

    pdf.drawString(
        content_x + content_width / 2,
        cursor - 31,
        f"Account: {voucher.account_number}",
    )

    pdf.drawString(
        content_x + content_width / 2,
        cursor - 43,
        f"Title: {voucher.account_title[:28]}",
    )

    signature_y = y + 30
    signature_width = (content_width - 18) / 3

    signatures = (
        "Student Signature",
        "Bank Officer",
        "Authorized Officer",
    )

    for index, title in enumerate(signatures):
        line_x = (
            content_x
            + index * (signature_width + 9)
        )

        pdf.setStrokeColor(colors.HexColor("#697A9B"))
        pdf.setLineWidth(0.7)

        pdf.line(
            line_x,
            signature_y + 12,
            line_x + signature_width,
            signature_y + 12,
        )

        pdf.setFillColor(ink)
        pdf.setFont("Helvetica-Bold", 4.8)

        pdf.drawCentredString(
            line_x + signature_width / 2,
            signature_y + 3,
            title,
        )

    pdf.setFillColor(gold)
    pdf.setFont("Helvetica-Bold", 4.5)

    pdf.drawCentredString(
        x + width / 2,
        y + 8,
        "AI LMS | COMPUTER GENERATED VOUCHER",
    )


@login_required
def download_fee_voucher(request):
    student = get_logged_in_student(
        request.user,
    )

    is_student_card_fee = (
        request.GET.get("voucher_type")
        == "student_card"
    )

    if is_student_card_fee:
        _, voucher = get_student_card_fee_voucher(
            student,
        )
    else:
        voucher = get_latest_student_voucher(
            student,
        )

    if voucher is None:
        messages.error(
            request,
            "Voucher nahi mila.",
        )
        return redirect("student_dashboard")

    if voucher.voucher_type == "semester":
        voucher = _apply_automatic_late_fee(
            voucher,
        )

    buffer = BytesIO()

    page_width, page_height = landscape(A4)

    pdf = canvas.Canvas(
        buffer,
        pagesize=(page_width, page_height),
        pageCompression=1,
    )

    pdf.setTitle(
        f"AI LMS Fee Voucher - {voucher.voucher_no}"
    )

    margin = 12
    gap = 7

    copy_width = (
        page_width - (2 * margin) - (2 * gap)
    ) / 3

    copy_height = page_height - (2 * margin)

    labels = (
        "STUDENT COPY",
        "BANK COPY",
        "ADMIN COPY",
    )

    for index, label in enumerate(labels):
        x = margin + index * (copy_width + gap)

        _draw_voucher_copy(
            pdf,
            voucher,
            student,
            label,
            x,
            margin,
            copy_width,
            copy_height,
        )

    pdf.showPage()
    pdf.save()

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{voucher.voucher_no}.pdf"'
    )

    return response


# ============================================================
# Fee Receipt
# ============================================================

@login_required
def fee_receipt(request, voucher_id):
    vouchers = FeeVoucher.objects.select_related(
        "student",
        "student__user",
    )

    if _is_fee_admin(request.user):
        voucher = get_object_or_404(
            vouchers,
            pk=voucher_id,
        )
    else:
        student = get_logged_in_student(request.user)

        voucher = get_object_or_404(
            vouchers,
            pk=voucher_id,
            student=student,
        )

    payment = (
        voucher.payments
        .filter(status="Verified")
        .select_related("verified_by")
        .order_by("-reviewed_at", "-paid_at")
        .first()
    )

    if voucher.status != "Paid" or payment is None:
        messages.error(
            request,
            "Receipt sirf verified payment ke baad available hoti hai.",
        )
        return redirect("fee_voucher")

    return render(
        request,
        "fees/fee_receipt.html",
        {
            "voucher": voucher,
            "student": voucher.student,
            "payment": payment,
            "fee_rows": _fee_rows_for_voucher(voucher),
            "receipt_number": (
                f"RCP-{voucher.voucher_no}"
            ),
        },
    )


# ============================================================
# Admin Voucher Generation
# ============================================================

@fee_admin_required
def generate_fee_voucher(request):
    students = (
        StudentProfile.objects
        .select_related("user")
        .order_by("student_id")
    )

    fee_heads = (
        FeeHead.objects
        .filter(is_active=True)
        .order_by("display_order", "name")
    )

    if request.method == "POST":
        fee_mode = request.POST.get(
            "fee_mode",
            "legacy",
        )

        is_dynamic = fee_mode == "dynamic"

        try:
            student = students.get(
                pk=request.POST.get("student")
            )

            semester = int(
                request.POST.get("semester", 1)
            )

            if semester < 1:
                raise ValueError

            issue_date = date.fromisoformat(
                request.POST.get("issue_date")
                or str(timezone.localdate())
            )

            due_date = date.fromisoformat(
                request.POST.get("due_date", "")
            )

        except (
            StudentProfile.DoesNotExist,
            TypeError,
            ValueError,
        ):
            messages.error(
                request,
                "Student, semester ya date invalid hai.",
            )

        else:
            academic_year = issue_date.year

            term = FeeVoucher.get_term_from_month(
                issue_date.month
            )

            voucher_exists = (
                FeeVoucher.objects
                .filter(
                    student=student,
                    semester=semester,
                    academic_year=academic_year,
                    term=term,
                )
                .exists()
            )

            if voucher_exists:
                messages.error(
                    request,
                    (
                        "Is student ka is semester aur "
                        "session ka voucher pehle se mojood hai."
                    ),
                )

            else:
                selected_head_ids = request.POST.getlist(
                    "selected_fee_heads"
                )

                selected_heads = fee_heads.filter(
                    id__in=selected_head_ids
                )

                head_ids = {
                    fee_head.id
                    for fee_head in selected_heads
                }

                mandatory_heads = fee_heads.filter(
                    is_mandatory=True
                )

                for fee_head in mandatory_heads:
                    head_ids.add(fee_head.id)

                if is_dynamic and not head_ids:
                    messages.error(
                        request,
                        (
                            "Dynamic voucher ke liye kam az kam "
                            "ek fee head select karein."
                        ),
                    )

                else:
                    try:
                        with transaction.atomic():
                            voucher = FeeVoucher(
                                student=student,
                                semester=semester,
                                issue_date=issue_date,
                                due_date=due_date,
                                uses_dynamic_fee_heads=is_dynamic,
                                semester_fee=(
                                    MONEY_ZERO
                                    if is_dynamic
                                    else _parse_decimal(
                                        request.POST.get(
                                            "semester_fee"
                                        ),
                                        Decimal("2000.00"),
                                    )
                                ),
                                registration_fee=(
                                    MONEY_ZERO
                                    if is_dynamic
                                    else _parse_decimal(
                                        request.POST.get(
                                            "registration_fee"
                                        ),
                                        Decimal("1000.00"),
                                    )
                                ),
                                exam_fee=(
                                    MONEY_ZERO
                                    if is_dynamic
                                    else _parse_decimal(
                                        request.POST.get(
                                            "exam_fee"
                                        ),
                                        Decimal("1000.00"),
                                    )
                                ),
                                tuition_fee=(
                                    MONEY_ZERO
                                    if is_dynamic
                                    else _parse_decimal(
                                        request.POST.get(
                                            "tuition_fee"
                                        ),
                                        Decimal("500.00"),
                                    )
                                ),
                                library_fee=(
                                    MONEY_ZERO
                                    if is_dynamic
                                    else _parse_decimal(
                                        request.POST.get(
                                            "library_fee"
                                        ),
                                        Decimal("500.00"),
                                    )
                                ),
                                bank_name=(
                                    request.POST.get(
                                        "bank_name",
                                        "Meezan Bank",
                                    ).strip()
                                    or "Meezan Bank"
                                ),
                                branch_name=(
                                    request.POST.get(
                                        "branch_name",
                                        "Khanpur Branch",
                                    ).strip()
                                    or "Khanpur Branch"
                                ),
                                account_title=(
                                    request.POST.get(
                                        "account_title",
                                        (
                                            "AI Learning Management "
                                            "System"
                                        ),
                                    ).strip()
                                    or "AI Learning Management System"
                                ),
                                account_number=(
                                    request.POST.get(
                                        "account_number",
                                        "000000000000",
                                    ).strip()
                                    or "000000000000"
                                ),
                                iban=request.POST.get(
                                    "iban",
                                    "",
                                ).strip(),
                            )

                            voucher.save()

                            if is_dynamic:
                                chosen_heads = (
                                    fee_heads
                                    .filter(id__in=head_ids)
                                    .order_by(
                                        "display_order",
                                        "name",
                                    )
                                )

                                for fee_head in chosen_heads:
                                    amount = _parse_decimal(
                                        request.POST.get(
                                            f"fee_amount_{fee_head.id}",
                                            str(
                                                fee_head.default_amount
                                            ),
                                        ),
                                        fee_head.default_amount,
                                    )

                                    VoucherFeeItem.objects.create(
                                        voucher=voucher,
                                        fee_head=fee_head,
                                        title=fee_head.name,
                                        item_type=fee_head.item_type,
                                        amount=amount,
                                        is_refundable=(
                                            fee_head.is_refundable
                                        ),
                                        display_order=(
                                            fee_head.display_order
                                        ),
                                    )

                                voucher.recalculate_total()

                                voucher.save(
                                    update_fields=(
                                        "total_amount",
                                        "updated_at",
                                    )
                                )

                    except (
                        ValidationError,
                        IntegrityError,
                        ValueError,
                    ) as error:
                        messages.error(
                            request,
                            f"Voucher save nahi hua: {error}",
                        )

                    else:
                        messages.success(
                            request,
                            (
                                f"Voucher {voucher.voucher_no} "
                                "generate ho gaya."
                            ),
                        )

                        return redirect("all_fee_vouchers")

    return render(
        request,
        "fees/generate_fee_voucher.html",
        {
            "students": students,
            "today": timezone.localdate(),
            "fee_heads": fee_heads,
        },
    )


# ============================================================
# Admin Fee Dashboard
# ============================================================


def _filtered_fee_report(request):
    vouchers = FeeVoucher.objects.select_related(
        "student",
        "student__user",
    )

    selected_student = request.GET.get("student", "").strip()
    selected_semester = request.GET.get("semester", "").strip()
    selected_status = request.GET.get("status", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()

    if selected_student.isdigit():
        vouchers = vouchers.filter(student_id=selected_student)

    if selected_semester.isdigit():
        vouchers = vouchers.filter(semester=selected_semester)

    if selected_status in {"Pending", "Paid", "Overdue"}:
        vouchers = vouchers.filter(status=selected_status)

    try:
        if date_from:
            vouchers = vouchers.filter(
                issue_date__gte=date.fromisoformat(date_from)
            )
    except ValueError:
        date_from = ""

    try:
        if date_to:
            vouchers = vouchers.filter(
                issue_date__lte=date.fromisoformat(date_to)
            )
    except ValueError:
        date_to = ""

    return (
        vouchers.order_by("-issue_date", "-created_at"),
        {
            "selected_student": selected_student,
            "selected_semester": selected_semester,
            "selected_status": selected_status,
            "date_from": date_from,
            "date_to": date_to,
        },
    )


@fee_admin_required
def admin_fee_dashboard(request):
    vouchers, filters = _filtered_fee_report(request)

    total_vouchers = vouchers.count()
    paid_vouchers = vouchers.filter(status="Paid").count()
    pending_vouchers = vouchers.filter(status="Pending").count()
    overdue_vouchers = vouchers.filter(status="Overdue").count()

    total_collected = (
        vouchers.filter(status="Paid")
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or MONEY_ZERO
    )

    pending_amount = (
        vouchers.filter(status="Pending")
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or MONEY_ZERO
    )

    overdue_amount = (
        vouchers.filter(status="Overdue")
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or MONEY_ZERO
    )

    pending_payments = FeePayment.objects.filter(status="Pending").count()
    students = StudentProfile.objects.select_related("user").order_by("student_id")
    semesters = range(1, 9)
    report_vouchers = vouchers[:100]

    recent_payments = (
        FeePayment.objects
        .select_related(
            "voucher",
            "voucher__student",
            "voucher__student__user",
        )
        .order_by("-paid_at")[:5]
    )

    return render(
        request,
        "fees/admin_fee_dashboard.html",
        {
            "total_vouchers": total_vouchers,
            "paid_vouchers": paid_vouchers,
            "pending_vouchers": pending_vouchers,
            "overdue_vouchers": overdue_vouchers,
            "total_collected": total_collected,
            "pending_amount": pending_amount,
            "overdue_amount": overdue_amount,
            "pending_payments": pending_payments,
            "report_vouchers": report_vouchers,
            "recent_payments": recent_payments,
            "students": students,
            "semesters": semesters,
            "export_query": urlencode(
                {
                    key: value
                    for key, value in filters.items()
                    if value
                }
            ),
            **filters,
        },
    )


@fee_admin_required
def export_fee_report_csv(request):
    vouchers, _ = _filtered_fee_report(request)

    response = HttpResponse(
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        'attachment; filename="ai_lms_fee_report.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(
        [
            "Voucher Number",
            "Student Name",
            "Student ID",
            "Semester",
            "Session",
            "Issue Date",
            "Due Date",
            "Total Amount",
            "Status",
            "Transaction ID",
            "Payment Verified At",
        ]
    )

    for voucher in vouchers:
        verified_payment = (
            voucher.payments.filter(status="Verified")
            .order_by("-reviewed_at", "-paid_at")
            .first()
        )

        writer.writerow(
            [
                voucher.voucher_no,
                _student_name(voucher.student),
                voucher.student.student_id,
                voucher.semester,
                voucher.academic_session,
                voucher.issue_date.strftime("%d-%b-%Y"),
                voucher.due_date.strftime("%d-%b-%Y"),
                f"{voucher.total_amount:.2f}",
                voucher.status,
                (
                    verified_payment.transaction_id
                    if verified_payment
                    else ""
                ),
                (
                    timezone.localtime(
                        verified_payment.reviewed_at
                    ).strftime("%d-%b-%Y %I:%M %p")
                    if (
                        verified_payment
                        and verified_payment.reviewed_at
                    )
                    else ""
                ),
            ]
        )

    return response


@fee_admin_required
def fee_ledger(request):
    # Existing verified payments ko bhi ek dafa safely ledger mein sync karta hai.
    verified_payments = (
        FeePayment.objects
        .filter(status="Verified")
        .select_related("voucher")
    )

    for payment in verified_payments:
        _create_payment_ledger_entries(payment)

    entries = FeeLedgerEntry.objects.select_related(
        "voucher",
        "voucher__student",
        "voucher__student__user",
        "payment",
    )

    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()

    try:
        if date_from:
            entries = entries.filter(
                entry_date__date__gte=date.fromisoformat(date_from)
            )
    except ValueError:
        date_from = ""

    try:
        if date_to:
            entries = entries.filter(
                entry_date__date__lte=date.fromisoformat(date_to)
            )
    except ValueError:
        date_to = ""

    total_debits = (
        entries.aggregate(total=Sum("debit_amount")).get("total")
        or MONEY_ZERO
    )
    total_credits = (
        entries.aggregate(total=Sum("credit_amount")).get("total")
        or MONEY_ZERO
    )
    outstanding_amount = (
        FeeVoucher.objects.exclude(status="Paid")
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or MONEY_ZERO
    )

    return render(
        request,
        "fees/fee_ledger.html",
        {
            "entries": entries[:150],
            "total_debits": total_debits,
            "total_credits": total_credits,
            "outstanding_amount": outstanding_amount,
            "date_from": date_from,
            "date_to": date_to,
        },
    )

def _financial_report_data(request):
    date_from = request.GET.get(
        "date_from",
        "",
    ).strip()

    date_to = request.GET.get(
        "date_to",
        "",
    ).strip()

    try:
        parsed_from = (
            date.fromisoformat(date_from)
            if date_from
            else None
        )
    except ValueError:
        parsed_from = None
        date_from = ""

    try:
        parsed_to = (
            date.fromisoformat(date_to)
            if date_to
            else None
        )
    except ValueError:
        parsed_to = None
        date_to = ""

    verified_payments = (
        FeePayment.objects
        .filter(status="Verified")
        .select_related("voucher")
    )

    if parsed_from:
        verified_payments = verified_payments.filter(
            reviewed_at__date__gte=parsed_from,
        )

    if parsed_to:
        verified_payments = verified_payments.filter(
            reviewed_at__date__lte=parsed_to,
        )

    fee_items = VoucherFeeItem.objects.select_related(
        "voucher",
    )

    if parsed_from:
        fee_items = fee_items.filter(
            voucher__issue_date__gte=parsed_from,
        )

    if parsed_to:
        fee_items = fee_items.filter(
            voucher__issue_date__lte=parsed_to,
        )

    today = timezone.localdate()

    daily_collection = (
        FeePayment.objects
        .filter(
            status="Verified",
            reviewed_at__date=today,
        )
        .aggregate(
            total=Sum("voucher__total_amount")
        )
        .get("total")
        or MONEY_ZERO
    )

    monthly_collection = (
        FeePayment.objects
        .filter(
            status="Verified",
            reviewed_at__year=today.year,
            reviewed_at__month=today.month,
        )
        .aggregate(
            total=Sum("voucher__total_amount")
        )
        .get("total")
        or MONEY_ZERO
    )

    collected_amount = (
        verified_payments
        .aggregate(
            total=Sum("voucher__total_amount")
        )
        .get("total")
        or MONEY_ZERO
    )

    outstanding_vouchers = FeeVoucher.objects.exclude(
        status="Paid",
    )

    if parsed_from:
        outstanding_vouchers = outstanding_vouchers.filter(
            issue_date__gte=parsed_from,
        )

    if parsed_to:
        outstanding_vouchers = outstanding_vouchers.filter(
            issue_date__lte=parsed_to,
        )

    outstanding_amount = (
        outstanding_vouchers
        .aggregate(total=Sum("total_amount"))
        .get("total")
        or MONEY_ZERO
    )

    scholarship_total = (
        fee_items
        .filter(item_type="discount")
        .aggregate(total=Sum("amount"))
        .get("total")
        or MONEY_ZERO
    )

    late_fine_total = (
        fee_items
        .filter(
            item_type="fine",
            title__iexact=LATE_FEE_TITLE,
        )
        .aggregate(total=Sum("amount"))
        .get("total")
        or MONEY_ZERO
    )

    return {
        "date_from": date_from,
        "date_to": date_to,
        "daily_collection": daily_collection,
        "monthly_collection": monthly_collection,
        "collected_amount": collected_amount,
        "outstanding_amount": outstanding_amount,
        "outstanding_voucher_count": (
            outstanding_vouchers.count()
        ),
        "scholarship_total": scholarship_total,
        "late_fine_total": late_fine_total,
        "verified_payment_count": (
            verified_payments.count()
        ),
    }


@fee_admin_required
def financial_reports(request):
    return render(
        request,
        "fees/financial_reports.html",
        _financial_report_data(request),
    )


@fee_admin_required
def export_financial_report_csv(request):
    report = _financial_report_data(request)

    response = HttpResponse(
        content_type="text/csv; charset=utf-8",
    )

    response["Content-Disposition"] = (
        'attachment; filename="ai_lms_financial_summary.csv"'
    )

    writer = csv.writer(response)

    writer.writerow(["AI LMS Financial Summary"])
    writer.writerow(
        [
            "From Date",
            report["date_from"] or "All dates",
        ]
    )
    writer.writerow(
        [
            "To Date",
            report["date_to"] or "All dates",
        ]
    )

    writer.writerow([])
    writer.writerow(["Metric", "Amount (Rs.)"])

    writer.writerow(
        ["Today Collection", report["daily_collection"]]
    )

    writer.writerow(
        [
            "This Month Collection",
            report["monthly_collection"],
        ]
    )

    writer.writerow(
        [
            "Collected Amount (Filtered)",
            report["collected_amount"],
        ]
    )

    writer.writerow(
        [
            "Outstanding Receivable",
            report["outstanding_amount"],
        ]
    )

    writer.writerow(
        [
            "Scholarship Discounts",
            report["scholarship_total"],
        ]
    )

    writer.writerow(
        [
            "Late Payment Fines",
            report["late_fine_total"],
        ]
    )

    writer.writerow(
        [
            "Outstanding Voucher Count",
            report["outstanding_voucher_count"],
        ]
    )

    return response
@fee_admin_required
def all_fee_vouchers(request):
    vouchers = FeeVoucher.objects.select_related(
        "student",
        "student__user",
    )

    search = request.GET.get("q", "").strip()
    selected_status = request.GET.get(
        "status",
        "",
    ).strip()

    if search:
        vouchers = vouchers.filter(
            Q(voucher_no__icontains=search)
            | Q(student__student_id__icontains=search)
            | Q(student__user__username__icontains=search)
            | Q(student__user__first_name__icontains=search)
            | Q(student__user__last_name__icontains=search)
        )

    if selected_status in {
        "Pending",
        "Paid",
        "Overdue",
    }:
        vouchers = vouchers.filter(
            status=selected_status
        )

    return render(
        request,
        "fees/all_fee_vouchers.html",
        {
            "vouchers": vouchers.order_by("-created_at"),
            "search": search,
            "selected_status": selected_status,
        },
    )


@fee_admin_required
def edit_fee_voucher(request, voucher_id):
    voucher = get_object_or_404(
        FeeVoucher,
        pk=voucher_id,
    )

    if request.method == "POST":
        try:
            voucher.semester = int(
                request.POST.get(
                    "semester",
                    voucher.semester,
                )
            )

            voucher.issue_date = date.fromisoformat(
                request.POST.get(
                    "issue_date",
                    str(voucher.issue_date),
                )
            )

            voucher.due_date = date.fromisoformat(
                request.POST.get(
                    "due_date",
                    str(voucher.due_date),
                )
            )

        except (TypeError, ValueError):
            messages.error(
                request,
                "Semester ya date invalid hai.",
            )

        else:
            for field_name in (
                "semester_fee",
                "registration_fee",
                "exam_fee",
                "tuition_fee",
                "library_fee",
            ):
                if not voucher.uses_dynamic_fee_heads:
                    old_value = getattr(
                        voucher,
                        field_name,
                    )

                    setattr(
                        voucher,
                        field_name,
                        _parse_decimal(
                            request.POST.get(field_name),
                            old_value,
                        ),
                    )

            for field_name in (
                "bank_name",
                "branch_name",
                "account_title",
                "account_number",
                "iban",
            ):
                if field_name in request.POST:
                    setattr(
                        voucher,
                        field_name,
                        request.POST.get(
                            field_name,
                            "",
                        ).strip(),
                    )

            try:
                voucher.save()

                if voucher.uses_dynamic_fee_heads:
                    voucher.recalculate_total()

                    voucher.save(
                        update_fields=(
                            "total_amount",
                            "updated_at",
                        )
                    )

            except (
                ValidationError,
                IntegrityError,
            ) as error:
                messages.error(request, str(error))

            else:
                messages.success(
                    request,
                    "Voucher update ho gaya.",
                )

                return redirect("all_fee_vouchers")

    return render(
        request,
        "fees/edit_fee_voucher.html",
        {
            "voucher": voucher,
            "fee_rows": _fee_rows_for_voucher(voucher),
        },
    )


@fee_admin_required
def delete_fee_voucher(request, voucher_id):
    voucher = get_object_or_404(
        FeeVoucher,
        pk=voucher_id,
    )

    if request.method == "POST":
        voucher_number = voucher.voucher_no

        voucher.delete()

        messages.success(
            request,
            f"Voucher {voucher_number} delete ho gaya.",
        )

        return redirect("all_fee_vouchers")

    return render(
        request,
        "fees/delete_fee_voucher.html",
        {
            "voucher": voucher,
        },
    )


# ============================================================
# Payment Verification
# ============================================================

@fee_admin_required
@require_POST
def mark_fee_paid(request, voucher_id):
    voucher = get_object_or_404(
        FeeVoucher,
        pk=voucher_id,
    )

    messages.error(
        request,
        (
            f"Voucher {voucher.voucher_no} manually Paid nahi ho sakta. "
            "Student proof submit kare aur admin verification kare."
        ),
    )

    return redirect("fee_payment_history")


@fee_admin_required
@require_POST
def mark_fee_pending(request, voucher_id):
    voucher = get_object_or_404(
        FeeVoucher,
        pk=voucher_id,
    )

    if voucher.payments.filter(
        status="Verified"
    ).exists():
        messages.error(
            request,
            (
                "Verified payment wale voucher ko Pending "
                "nahi kiya ja sakta."
            ),
        )

        return redirect("all_fee_vouchers")

    voucher.status = "Pending"

    voucher.save(
        update_fields=(
            "status",
            "updated_at",
        )
    )

    messages.success(
        request,
        f"Voucher {voucher.voucher_no} Pending mark ho gaya.",
    )

    return redirect("all_fee_vouchers")


@fee_admin_required
def fee_payment_history(request):
    payments = FeePayment.objects.select_related(
        "voucher",
        "voucher__student",
        "voucher__student__user",
        "verified_by",
    )

    selected_status = request.GET.get(
        "status",
        "",
    ).strip()

    if selected_status in {
        "Pending",
        "Verified",
        "Rejected",
    }:
        payments = payments.filter(
            status=selected_status
        )

    counts = (
        FeePayment.objects
        .values("status")
        .annotate(total=Count("id"))
    )

    count_map = {
        item["status"]: item["total"]
        for item in counts
    }

    return render(
        request,
        "fees/payment_history.html",
        {
            "payments": payments.order_by("-paid_at"),
            "selected_status": selected_status,
            "pending_count": count_map.get(
                "Pending",
                0,
            ),
            "verified_count": count_map.get(
                "Verified",
                0,
            ),
            "rejected_count": count_map.get(
                "Rejected",
                0,
            ),
        },
    )


@fee_admin_required
@require_POST
@transaction.atomic
def verify_fee_payment(request, payment_id):
    payment = get_object_or_404(
        FeePayment.objects
        .select_for_update()
        .select_related("voucher"),
        pk=payment_id,
    )

    if payment.status != "Pending":
        messages.info(
            request,
            "Yeh payment request pehle review ho chuki hai.",
        )
        return redirect("fee_payment_history")

    reviewed_at = timezone.now()

    payment.status = "Verified"
    payment.verified_by = request.user
    payment.reviewed_at = reviewed_at

    payment.save(
        update_fields=(
            "status",
            "verified_by",
            "reviewed_at",
        )
    )

    voucher = FeeVoucher.objects.select_for_update().get(
        pk=payment.voucher_id
    )

    voucher.status = "Paid"

    voucher.save(
        update_fields=(
            "status",
            "updated_at",
        )
    )

    if voucher.voucher_type == "student_card":
        StudentCardFeeAccount.objects.update_or_create(
            student=voucher.student,
            defaults={
                "amount": voucher.total_amount,
                "status": "Paid",
                "paid_voucher": voucher,
            },
        )

    _create_payment_ledger_entries(payment)

    voucher.payments.filter(
        status="Pending"
    ).exclude(
        pk=payment.pk
    ).update(
        status="Rejected",
        remarks=(
            "Another payment request was verified "
            "for this voucher."
        ),
        reviewed_at=reviewed_at,
        verified_by=request.user,
    )

    messages.success(
        request,
        f"Payment {payment.transaction_id} verify ho gayi.",
    )

    return redirect("fee_payment_history")


@fee_admin_required
@require_POST
@transaction.atomic
def reject_fee_payment(request, payment_id):
    payment = get_object_or_404(
        FeePayment.objects
        .select_for_update()
        .select_related("voucher"),
        pk=payment_id,
    )

    if payment.status != "Pending":
        messages.info(
            request,
            "Yeh payment request pehle review ho chuki hai.",
        )
        return redirect("fee_payment_history")

    remarks = request.POST.get(
        "remarks",
        "",
    ).strip()

    if len(remarks) < 3:
        messages.error(
            request,
            "Reject karne ki wajah likhein.",
        )
        return redirect("fee_payment_history")

    payment.status = "Rejected"
    payment.remarks = remarks
    payment.verified_by = request.user
    payment.reviewed_at = timezone.now()

    payment.save(
        update_fields=(
            "status",
            "remarks",
            "verified_by",
            "reviewed_at",
        )
    )

    voucher = FeeVoucher.objects.select_for_update().get(
        pk=payment.voucher_id
    )

    if not voucher.payments.filter(
        status="Verified"
    ).exists():
        voucher.status = (
            "Overdue"
            if voucher.due_date < timezone.localdate()
            else "Pending"
        )

        voucher.save(
            update_fields=(
                "status",
                "updated_at",
            )
        )

    messages.success(
        request,
        f"Payment {payment.transaction_id} reject ho gayi.",
    )

    return redirect("fee_payment_history")