import os
from django.http import FileResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from apps.analysis.models import AnalysisResult
from .models import PDFReport
from .generator import generate_pdf_report


class DownloadPDFView(APIView):
    """
    GET /api/reports/download/<analysis_id>/
    Генерирует (если нет) и отдаёт PDF-отчёт.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        try:
            analysis = AnalysisResult.objects.get(
                id=analysis_id,
                oct_image__doctor=request.user,
                status='completed',
            )
        except AnalysisResult.DoesNotExist:
            return Response({'error': 'Анализ не найден.'}, status=status.HTTP_404_NOT_FOUND)

        # Если PDF уже есть — отдаём его
        if hasattr(analysis, 'pdf_report') and os.path.exists(analysis.pdf_report.pdf_file.path):
            pdf_path = analysis.pdf_report.pdf_file.path
        else:
            # Генерируем новый PDF
            pdf_path = generate_pdf_report(analysis)
            PDFReport.objects.update_or_create(
                analysis_result=analysis,
                defaults={'pdf_file': pdf_path.replace(
                    str(os.path.dirname(pdf_path)) + '/', 'reports/'
                )}
            )

        response = FileResponse(
            open(pdf_path, 'rb'),
            content_type='application/pdf'
        )
        response['Content-Disposition'] = f'attachment; filename="report_{analysis_id}.pdf"'
        return response