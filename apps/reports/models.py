from django.db import models
from apps.analysis.models import AnalysisResult


class PDFReport(models.Model):
    """Сгенерированный PDF-отчёт по результату анализа."""

    # Один результат — один PDF
    analysis_result = models.OneToOneField(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='pdf_report',
        verbose_name='Результат анализа'
    )
    # PDF сохраняется в media/reports/
    pdf_file = models.FileField(
        upload_to='reports/',
        verbose_name='PDF файл'
    )
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'PDF отчёт'
        verbose_name_plural = 'PDF отчёты'
        ordering = ['-generated_at']

    def __str__(self):
        return f'Отчёт #{self.pk} для анализа #{self.analysis_result_id}'