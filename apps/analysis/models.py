from django.db import models
from django.contrib.auth.models import User


class ModelVersion(models.Model):
    """Версия нейросети. Администратор загружает файл весов через админку."""

    version_name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Версия',
        help_text='Например: v1.0, v2.1'
    )
    # Файл весов (.h5, .pt, .onnx) сохраняется в папку media/model_weights/
    file_path = models.FileField(
        upload_to='model_weights/',
        verbose_name='Файл весов модели'
    )
    is_active = models.BooleanField(
        default=False,
        verbose_name='Активная версия',
        help_text='Только одна версия может быть активной'
    )
    accuracy = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Точность (%)',
        help_text='Точность на тестовой выборке'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Описание изменений'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Версия модели'
        verbose_name_plural = 'Версии модели'
        ordering = ['-created_at']  # Сортировка: новые первые

    def __str__(self):
        status = ' [АКТИВНА]' if self.is_active else ''
        return f'{self.version_name}{status}'

    def save(self, *args, **kwargs):
        # Если эту версию делаем активной — деактивируем все остальные
        if self.is_active:
            ModelVersion.objects.exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class OCTImage(models.Model):
    """Загруженный снимок глаза (ОКТ)."""

    EYE_TYPE_CHOICES = [
        ('od', 'Правый глаз (OD)'),
        ('os', 'Левый глаз (OS)'),
        ('both', 'Оба глаза'),
    ]

    FORMAT_CHOICES = [
        ('dicom', 'DICOM'),
        ('png', 'PNG'),
        ('jpeg', 'JPEG'),
    ]

    doctor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='oct_images',
        verbose_name='Врач'
    )
    # Оригинальный файл сохраняется в media/oct_images/
    original_image = models.FileField(
        upload_to='oct_images/',
        verbose_name='Оригинальный снимок'
    )
    # PNG версия для показа в браузере (конвертируем из DICOM)
    preview_image = models.ImageField(
        upload_to='oct_previews/',
        null=True,
        blank=True,
        verbose_name='Превью (PNG)'
    )
    file_format = models.CharField(
        max_length=10,
        choices=FORMAT_CHOICES,
        verbose_name='Формат файла'
    )
    eye_type = models.CharField(
        max_length=10,
        choices=EYE_TYPE_CHOICES,
        default='od',
        verbose_name='Глаз'
    )
    # Анонимный ID пациента из DICOM-тега (не ФИО, только ID)
    patient_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='ID пациента'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Снимок ОКТ'
        verbose_name_plural = 'Снимки ОКТ'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f'Снимок #{self.pk} от {self.doctor.username} ({self.uploaded_at:%d.%m.%Y})'


class AnalysisResult(models.Model):
    """Результат анализа снимка нейросетью."""

    PATHOLOGY_CHOICES = [
        ('normal', 'Норма'),
        ('dmo', 'Диабетический макулярный отек'),
        ('amd_dry', 'Сухая ВМД'),
        ('amd_wet', 'Влажная ВМД'),
        ('other', 'Другая патология'),
        ('invalid', 'Снимок не распознан'),
    ]

    STATUS_CHOICES = [
        ('pending', 'В очереди'),
        ('processing', 'Обрабатывается'),
        ('completed', 'Завершено'),
        ('error', 'Ошибка'),
    ]

    FEEDBACK_CHOICES = [
        ('confirmed', 'Подтверждено врачом'),
        ('incorrect', 'Нейросеть ошиблась'),
    ]

    # Один снимок — один результат
    oct_image = models.OneToOneField(
        OCTImage,
        on_delete=models.CASCADE,
        related_name='analysis',
        verbose_name='Снимок'
    )
    # Запоминаем, какой версией модели делался анализ
    model_version = models.ForeignKey(
        ModelVersion,
        on_delete=models.SET_NULL,  # Если модель удалят — результат сохраняем
        null=True,
        blank=True,
        related_name='analyses',
        verbose_name='Версия модели'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Статус'
    )
    pathology_type = models.CharField(
        max_length=20,
        choices=PATHOLOGY_CHOICES,
        blank=True,
        verbose_name='Тип патологии'
    )
    # Уверенность в процентах: 0.0 — 100.0
    confidence = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Уверенность (%)'
    )
    # Тепловая карта сохраняется в media/heatmaps/
    heatmap_image = models.ImageField(
        upload_to='heatmaps/',
        null=True,
        blank=True,
        verbose_name='Тепловая карта (Heatmap)'
    )
    # JSON с координатами зон поражения от нейросети
    analysis_coordinates = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Координаты зон поражения'
    )
    # Обратная связь от врача
    doctor_feedback = models.CharField(
        max_length=20,
        choices=FEEDBACK_CHOICES,
        null=True,
        blank=True,
        verbose_name='Обратная связь врача'
    )
    error_message = models.TextField(
        blank=True,
        verbose_name='Сообщение об ошибке'
    )
    analyzed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Результат анализа'
        verbose_name_plural = 'Результаты анализа'
        ordering = ['-analyzed_at']

    def __str__(self):
        return f'Анализ #{self.pk} — {self.get_pathology_type_display()} ({self.confidence or 0:.1f}%)'

    def get_pathology_display_ru(self):
        """Возвращает читаемое название патологии для отображения врачу."""
        return self.get_pathology_type_display()