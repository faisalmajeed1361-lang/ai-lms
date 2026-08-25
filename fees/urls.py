from django.urls import path

from . import views


urlpatterns = [
    path("voucher/", views.fee_voucher, name="fee_voucher"),
    path("download/", views.download_fee_voucher, name="download_fee_voucher"),
    path("pay/", views.pay_fee, name="pay_fee"),
    path("receipt/<int:voucher_id>/", views.fee_receipt, name="fee_receipt"),
    path("admin/generate/", views.generate_fee_voucher, name="generate_fee_voucher"),
    path("mark-paid/<int:voucher_id>/", views.mark_fee_paid, name="mark_fee_paid"),
    path("mark-pending/<int:voucher_id>/", views.mark_fee_pending, name="mark_fee_pending"),
    path("admin/", views.admin_fee_dashboard, name="admin_fee_dashboard"),
    path("admin/report/export/", views.export_fee_report_csv, name="export_fee_report_csv"),
    path("admin/ledger/", views.fee_ledger, name="fee_ledger"),
    path("admin/all/", views.all_fee_vouchers, name="all_fee_vouchers"),
    path("admin/payments/", views.fee_payment_history, name="fee_payment_history"),
    path("admin/payments/<int:payment_id>/verify/", views.verify_fee_payment, name="verify_fee_payment"),
    path("admin/payments/<int:payment_id>/reject/", views.reject_fee_payment, name="reject_fee_payment"),
    path("admin/edit/<int:voucher_id>/", views.edit_fee_voucher, name="edit_fee_voucher"),
    path("admin/delete/<int:voucher_id>/", views.delete_fee_voucher, name="delete_fee_voucher"),
    path(
        "admin/financial-reports/",
        views.financial_reports,
        name="financial_reports",
    ),
    path(
        "admin/financial-reports/export/",
        views.export_financial_report_csv,
        name="export_financial_report_csv",
    ),
        path(
        "student-card/",
        views.student_card_fee_voucher,
        name="student_card_fee_voucher",
    ),
]