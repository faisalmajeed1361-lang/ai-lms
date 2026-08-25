from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.db.models import Q
from students.models import StudentProfile


def current_year():
    return timezone.localdate().year


class FeeHead(models.Model):
    ITEM_TYPE_CHOICES = (
        ("charge", "Regular Charge"),
        ("discount", "Discount / Scholarship"),
        ("fine", "Fine"),
        ("arrears", "Previous Balance / Arrears"),
        ("refund", "Refund"),
    )

    name = models.CharField(
        max_length=120,
        unique=True,
    )

    code = models.SlugField(
        max_length=80,
        unique=True,
    )

    default_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
    )

    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="charge",
    )

    is_mandatory = models.BooleanField(
        default=False,
    )

    is_refundable = models.BooleanField(
        default=False,
    )

    is_active = models.BooleanField(
        default=True,
    )

    display_order = models.PositiveSmallIntegerField(
        default=1,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "display_order",
            "name",
        )

    def __str__(self):
        return f"{self.name} - Rs. {self.default_amount}"


class FeeVoucher(models.Model):
    TERM_CHOICES = (
        ("Fall", "Fall"),
        ("Summer", "Summer"),
        ("Spring", "Spring"),
    )

    STATUS_CHOICES = (
        ("Pending", "Pending"),
        ("Paid", "Paid"),
        ("Overdue", "Overdue"),
    )
    VOUCHER_TYPE_CHOICES = (
        ("semester", "Semester Fee"),
        ("student_card", "Student Identity Card Fee"),
    )
    voucher_no = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
    )
    voucher_type = models.CharField(
        max_length=20,
        choices=VOUCHER_TYPE_CHOICES,
        default="semester",
        db_index=True,
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="fee_vouchers",
    )

    semester = models.PositiveIntegerField(
        default=1,
    )

    academic_year = models.PositiveIntegerField(
        default=current_year,
    )

    term = models.CharField(
        max_length=20,
        choices=TERM_CHOICES,
        blank=True,
    )

    # Existing fixed charges. Purane vouchers ke liye yeh fields
    # bilkul same rakhi gayi hain.
    semester_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=2000,
    )

    registration_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1000,
    )

    exam_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1000,
    )

    tuition_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=500,
    )

    library_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=500,
    )

    # New dynamic fee system ka switch.
    uses_dynamic_fee_heads = models.BooleanField(
        default=False,
        help_text=(
            "Enable karne par total dynamic fee items "
            "se calculate hoga."
        ),
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=5000,
    )

    bank_name = models.CharField(
        max_length=150,
        default="Meezan Bank",
    )

    branch_name = models.CharField(
        max_length=150,
        default="Khanpur Branch",
    )

    account_title = models.CharField(
        max_length=150,
        default="AI Learning Management System",
    )

    account_number = models.CharField(
        max_length=50,
        default="000000000000",
    )

    iban = models.CharField(
        max_length=50,
        blank=True,
        default="",
    )

    issue_date = models.DateField(
        default=timezone.localdate,
    )

    due_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "-academic_year",
            "-created_at",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "student",
                    "semester",
                    "academic_year",
                    "term",
                ),
                condition=Q(
                    voucher_type="semester",
                ),
                name="unique_student_semester_fee_voucher",
            ),
            models.UniqueConstraint(
                fields=(
                    "student",
                    "issue_date",
                ),
                condition=Q(
                    voucher_type="student_card",
                ),
                name="unique_student_card_fee_voucher_per_day",
            ),
        ]

    @property
    def academic_session(self):
        return f"{self.term} {self.academic_year}"

    @property
    def legacy_total(self):
        return (
            self.semester_fee
            + self.registration_fee
            + self.exam_fee
            + self.tuition_fee
            + self.library_fee
        )

    @property
    def dynamic_total(self):
        if not self.pk:
            return Decimal("0.00")

        total = Decimal("0.00")

        for item in self.fee_items.all():
            total += item.signed_amount

        return max(Decimal("0.00"), total)

    @staticmethod
    def get_term_from_month(month):
        if month <= 5:
            return "Fall"

        if month <= 8:
            return "Summer"

        return "Spring"

    def recalculate_total(self):
        if self.uses_dynamic_fee_heads and self.pk:
            self.total_amount = self.dynamic_total
        else:
            self.total_amount = self.legacy_total

        return self.total_amount

    def clean(self):
        super().clean()

        if (
            self.due_date
            and self.issue_date
            and self.due_date < self.issue_date
        ):
            raise ValidationError(
                {
                    "due_date": (
                        "Due date issue date se pehle "
                        "nahi ho sakti."
                    )
                }
            )

    def save(self, *args, **kwargs):
        if not self.issue_date:
            self.issue_date = timezone.localdate()

        self.academic_year = self.issue_date.year
        self.term = self.get_term_from_month(
            self.issue_date.month
        )

        if not self.uses_dynamic_fee_heads:
            self.total_amount = self.legacy_total

            if not self.voucher_no and self.student_id:
             if self.voucher_type == "student_card":
                self.voucher_no = (
                    f"CARD"
                    f"{self.issue_date:%Y%m%d}"
                    f"{self.student_id:05d}"
                )
            else:
                term_code = {
                    "Fall": "FA",
                    "Summer": "SU",
                    "Spring": "SP",
                }.get(
                    self.term,
                    "TR",
                )

                self.voucher_no = (
                    f"FEE{self.academic_year}"
                    f"{term_code}"
                    f"{self.student_id:05d}"
                    f"S{self.semester}"
                )

        if (
            self.status != "Paid"
            and self.due_date
            and self.due_date < timezone.localdate()
        ):
            self.status = "Overdue"

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.voucher_no} - "
            f"{self.student.student_id} - "
            f"Rs. {self.total_amount}"
        )


class VoucherFeeItem(models.Model):
    ITEM_TYPE_CHOICES = FeeHead.ITEM_TYPE_CHOICES

    voucher = models.ForeignKey(
        FeeVoucher,
        on_delete=models.CASCADE,
        related_name="fee_items",
    )

    fee_head = models.ForeignKey(
        FeeHead,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="voucher_items",
    )

    title = models.CharField(
        max_length=120,
    )

    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="charge",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
    )

    is_refundable = models.BooleanField(
        default=False,
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    display_order = models.PositiveSmallIntegerField(
        default=1,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "display_order",
            "id",
        )

    @property
    def signed_amount(self):
        if self.item_type in {
            "discount",
            "refund",
        }:
            return -self.amount

        return self.amount

    def save(self, *args, **kwargs):
        if self.fee_head:
            if not self.title:
                self.title = self.fee_head.name

            if self.amount is None:
                self.amount = self.fee_head.default_amount

            if self.item_type == "charge":
                self.item_type = self.fee_head.item_type

            self.is_refundable = self.fee_head.is_refundable

        super().save(*args, **kwargs)

        if self.voucher_id and self.voucher.uses_dynamic_fee_heads:
            self.voucher.recalculate_total()
            self.voucher.save(
                update_fields=(
                    "total_amount",
                    "updated_at",
                )
            )

    def delete(self, *args, **kwargs):
        voucher = self.voucher
        super().delete(*args, **kwargs)

        if voucher.uses_dynamic_fee_heads:
            voucher.recalculate_total()
            voucher.save(
                update_fields=(
                    "total_amount",
                    "updated_at",
                )
            )

    def __str__(self):
        return (
            f"{self.voucher.voucher_no} - "
            f"{self.title} - Rs. {self.amount}"
        )


class FeePayment(models.Model):
    PAYMENT_METHODS = (
        ("Bank Transfer", "Bank Transfer"),
    )

    STATUS_CHOICES = (
        ("Pending", "Pending"),
        ("Verified", "Verified"),
        ("Rejected", "Rejected"),
    )

    voucher = models.ForeignKey(
        FeeVoucher,
        on_delete=models.CASCADE,
        related_name="payments",
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHODS,
        default="Bank Transfer",
    )

    transaction_id = models.CharField(
        max_length=100,
        unique=True,
    )

    payment_proof = models.ImageField(
        upload_to="fee_payments/%Y/%m/",
    )

    remarks = models.TextField(
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending",
        db_index=True,
    )

    paid_at = models.DateTimeField(
        auto_now_add=True,
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        ordering = (
            "-paid_at",
        )

    @property
    def can_download_receipt(self):
        return self.status == "Verified"

    def __str__(self):
        return (
            f"{self.transaction_id} - "
            f"{self.voucher.voucher_no} - "
            f"{self.status}"
        )


class FeeLedgerEntry(models.Model):
    ENTRY_TYPE_CHOICES = (
        ("bank_debit", "Bank Collection (Debit)"),
        ("receivable_credit", "Fee Receivable (Credit)"),
    )

    voucher = models.ForeignKey(
        FeeVoucher,
        on_delete=models.CASCADE,
        related_name="ledger_entries",
    )

    payment = models.ForeignKey(
        FeePayment,
        on_delete=models.CASCADE,
        related_name="ledger_entries",
    )

    entry_type = models.CharField(
        max_length=30,
        choices=ENTRY_TYPE_CHOICES,
    )

    entry_date = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )

    description = models.CharField(
        max_length=255,
    )

    debit_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    credit_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ("-entry_date", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("payment", "entry_type"),
                name="unique_payment_ledger_entry_type",
            ),
        ]

    def clean(self):
        super().clean()

        if self.debit_amount > 0 and self.credit_amount > 0:
            raise ValidationError(
                "Ek ledger entry mein debit aur credit dono nahi ho sakte."
            )

        if self.debit_amount == 0 and self.credit_amount == 0:
            raise ValidationError(
                "Ledger entry mein debit ya credit amount zaroori hai."
            )

    def __str__(self):
        return (
            f"{self.voucher.voucher_no} - {self.entry_type} - "
            f"Dr {self.debit_amount} / Cr {self.credit_amount}"
        )

class StudentCardFeeAccount(models.Model):
    STATUS_CHOICES = (
        ("Pending", "Pending"),
        ("Paid", "Paid"),
    )

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="student_card_fee_account",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("500.00"),
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending",
        db_index=True,
    )

    paid_voucher = models.ForeignKey(
        FeeVoucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="paid_student_card_accounts",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "student__student_id",
        )

    def __str__(self):
        return (
            f"Student Card Fee - "
            f"{self.student.student_id} - "
            f"{self.status}"
        )