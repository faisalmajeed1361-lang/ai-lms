from django.contrib import admin

from .models import (
    FeeHead,
    FeePayment,
    FeeVoucher,
    VoucherFeeItem,
)


@admin.register(FeeHead)
class FeeHeadAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "item_type",
        "default_amount",
        "is_mandatory",
        "is_refundable",
        "is_active",
        "display_order",
    )

    list_filter = (
        "item_type",
        "is_mandatory",
        "is_refundable",
        "is_active",
    )

    search_fields = (
        "name",
        "code",
    )

    ordering = (
        "display_order",
        "name",
    )


class VoucherFeeItemInline(admin.TabularInline):
    model = VoucherFeeItem
    extra = 0

    fields = (
        "fee_head",
        "title",
        "item_type",
        "amount",
        "is_refundable",
        "display_order",
        "notes",
    )


@admin.register(FeeVoucher)
class FeeVoucherAdmin(admin.ModelAdmin):
    list_display = (
        "voucher_no",
        "student",
        "semester",
        "academic_session",
        "total_amount",
        "uses_dynamic_fee_heads",
        "status",
        "due_date",
    )

    list_filter = (
        "status",
        "uses_dynamic_fee_heads",
        "semester",
        "term",
        "academic_year",
    )

    search_fields = (
        "voucher_no",
        "student__student_id",
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
    )

    readonly_fields = (
        "voucher_no",
        "academic_year",
        "term",
        "total_amount",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "student",
        "student__user",
    )

    ordering = (
        "-academic_year",
        "-created_at",
    )

    inlines = (
        VoucherFeeItemInline,
    )

    fieldsets = (
        (
            "Student and Session",
            {
                "fields": (
                    "voucher_no",
                    "student",
                    "semester",
                    "academic_year",
                    "term",
                    "issue_date",
                    "due_date",
                    "status",
                )
            },
        ),
        (
            "Dynamic Fee Heads",
            {
                "fields": (
                    "uses_dynamic_fee_heads",
                    "total_amount",
                ),
                "description": (
                    "Is option ko tick karne ke baad "
                    "neeche Fee Items se charges add karein."
                ),
            },
        ),
        (
            "Legacy Fixed Charges",
            {
                "fields": (
                    "semester_fee",
                    "registration_fee",
                    "exam_fee",
                    "tuition_fee",
                    "library_fee",
                ),
            },
        ),
        (
            "Bank Details",
            {
                "fields": (
                    "bank_name",
                    "branch_name",
                    "account_title",
                    "account_number",
                    "iban",
                )
            },
        ),
        (
            "System Details",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_id",
        "voucher",
        "student_name",
        "payment_method",
        "status",
        "paid_at",
        "reviewed_at",
    )

    list_filter = (
        "status",
        "payment_method",
        "paid_at",
    )

    search_fields = (
        "transaction_id",
        "voucher__voucher_no",
        "voucher__student__student_id",
        "voucher__student__user__username",
    )

    readonly_fields = (
        "paid_at",
        "reviewed_at",
        "verified_by",
    )

    list_select_related = (
        "voucher",
        "voucher__student",
        "voucher__student__user",
        "verified_by",
    )

    @admin.display(description="Student")
    def student_name(self, payment):
        user = payment.voucher.student.user
        return user.get_full_name() or user.username