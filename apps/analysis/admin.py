from django.contrib import admin
from .models import ModelVersion, OCTImage, AnalysisResult


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ['version_name', 'is_active', 'accuracy', 'created_at']
    list_filter = ['is_active']
    # Кнопка активации прямо из списка
    actions = ['activate_version']

    def activate_version(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, 'Выберите ровно одну версию для активации.')
            return
        version = queryset.first()
        version.is_active = True
        version.save()  # метод save() сам деактивирует остальные
        self.message_user(request, f'Версия {version.version_name} активирована.')
    activate_version.short_description = 'Активировать выбранную версию'


@admin.register(OCTImage)
class OCTImageAdmin(admin.ModelAdmin):
    list_display = ['id', 'doctor', 'eye_type', 'file_format', 'patient_id', 'uploaded_at']
    list_filter = ['eye_type', 'file_format']
    search_fields = ['doctor__username', 'patient_id']
    date_hierarchy = 'uploaded_at'


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ['id', 'oct_image', 'status', 'pathology_type', 'confidence', 'doctor_feedback', 'analyzed_at']
    list_filter = ['status', 'pathology_type', 'doctor_feedback']
    date_hierarchy = 'analyzed_at'