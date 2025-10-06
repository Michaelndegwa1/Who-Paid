from django.contrib import admin
from .models import UploadedPDF, Transaction


@admin.register(UploadedPDF)
class UploadedPDFAdmin(admin.ModelAdmin):
    list_display = ("id", "file", "user", "uploaded_at", "is_processed")
    list_filter = ("is_processed", "uploaded_at")
    search_fields = ("file", "user__username")
    date_hierarchy = "uploaded_at"


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "pdf", "sender_name", "amount", "date", "created_at")
    list_filter = ("date", "sender_name")
    search_fields = ("sender_name",)
    date_hierarchy = "date"
