from django.contrib import admin
from .models import DoctorProfile


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'license_number', 'specialization', 'created_at']
    search_fields = ['user__username', 'user__email', 'license_number']