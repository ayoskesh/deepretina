from django.contrib import admin
from .models import PDFReport


@admin.register(PDFReport)
class PDFReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'analysis_result', 'generated_at']
    date_hierarchy = 'generated_at'