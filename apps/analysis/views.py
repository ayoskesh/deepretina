from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import OCTImage, AnalysisResult, ModelVersion
from apps.images.serializers import AnalysisResultSerializer


class AnalyzeView(APIView):
    """
    POST /api/analysis/analyze/
    Запускает анализ снимка нейросетью (в очередь Celery).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        oct_image_id = request.data.get('oct_image_id')
        if not oct_image_id:
            return Response(
                {'error': 'Укажите oct_image_id.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Проверяем, что снимок принадлежит этому врачу
        try:
            oct_image = OCTImage.objects.get(id=oct_image_id, doctor=request.user)
        except OCTImage.DoesNotExist:
            return Response(
                {'error': 'Снимок не найден.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Проверяем, что есть активная версия модели
        if not ModelVersion.objects.filter(is_active=True).exists():
            return Response(
                {'error': 'Нет активной версии нейросети. Обратитесь к администратору.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        analysis = oct_image.analysis
        if analysis.status == 'processing':
            return Response(
                {'error': 'Снимок уже обрабатывается.'},
                status=status.HTTP_409_CONFLICT
            )

        # Меняем статус и отправляем задачу в Celery
        analysis.status = 'processing'
        analysis.save()

        # Импортируем задачу и запускаем асинхронно
        from apps.analysis.tasks import analyze_oct_image
        analyze_oct_image.delay(oct_image.id)

        return Response({
            'message': 'Анализ запущен. Обычно занимает до 20 секунд.',
            'analysis_id': analysis.id,
            'status': 'processing',
        })


class AnalysisStatusView(APIView):
    """
    GET /api/analysis/status/<oct_image_id>/
    Возвращает текущий статус и результат анализа.
    Фронтенд опрашивает этот endpoint каждые 2 секунды (polling).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, oct_image_id):
        try:
            oct_image = OCTImage.objects.get(id=oct_image_id, doctor=request.user)
            analysis = oct_image.analysis
        except (OCTImage.DoesNotExist, AnalysisResult.DoesNotExist):
            return Response({'error': 'Не найдено.'}, status=status.HTTP_404_NOT_FOUND)

        return Response(AnalysisResultSerializer(analysis).data)


class HistoryView(APIView):
    """
    GET /api/analysis/history/
    История всех анализов текущего врача.
    Поддерживает фильтрацию по дате: ?date=2024-01-15
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        images = OCTImage.objects.filter(
            doctor=request.user
        ).select_related('analysis').order_by('-uploaded_at')

        # Фильтр по дате
        date_filter = request.query_params.get('date')
        if date_filter:
            images = images.filter(uploaded_at__date=date_filter)

        results = []
        for img in images:
            try:
                analysis = img.analysis
                results.append({
                    'oct_image_id': img.id,
                    'patient_id': img.patient_id or '—',
                    # Вот эта строка — имя врача:
                    'doctor_name': img.doctor.get_full_name() or img.doctor.username,
                    'preview_url': request.build_absolute_uri(img.preview_image.url)
                                   if img.preview_image else None,
                    'eye_type': img.get_eye_type_display(),
                    'uploaded_at': img.uploaded_at,
                    'status': analysis.status,
                    'pathology': analysis.get_pathology_type_display(),
                    'confidence': analysis.confidence,
                    'analysis_id': analysis.id,
                })
            except AnalysisResult.DoesNotExist:
                continue

        return Response(results)


class FeedbackView(APIView):
    """
    POST /api/analysis/feedback/
    Врач подтверждает или отмечает ошибку нейросети.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        analysis_id = request.data.get('analysis_id')
        feedback = request.data.get('feedback')  # 'confirmed' или 'incorrect'

        if feedback not in ('confirmed', 'incorrect'):
            return Response(
                {'error': 'Значение feedback должно быть "confirmed" или "incorrect".'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            analysis = AnalysisResult.objects.get(
                id=analysis_id,
                oct_image__doctor=request.user,
                status='completed',
            )
        except AnalysisResult.DoesNotExist:
            return Response({'error': 'Анализ не найден.'}, status=status.HTTP_404_NOT_FOUND)

        analysis.doctor_feedback = feedback
        analysis.save(update_fields=['doctor_feedback'])

        # Если врач сказал "ошибка" — сохраняем снимок в отдельную папку для дообучения
        if feedback == 'incorrect':
            self._mark_for_retraining(analysis)

        return Response({'message': 'Обратная связь сохранена.'})

    def _mark_for_retraining(self, analysis):
        """Помечает снимок для дальнейшего дообучения нейросети."""
        import shutil, os
        from django.conf import settings

        retraining_dir = os.path.join(settings.MEDIA_ROOT, 'retraining')
        os.makedirs(retraining_dir, exist_ok=True)

        src = analysis.oct_image.original_image.path
        filename = os.path.basename(src)
        dst = os.path.join(retraining_dir, f'incorrect_{analysis.id}_{filename}')

        try:
            shutil.copy2(src, dst)
        except Exception as e:
            print(f'Не удалось скопировать снимок для дообучения: {e}')


class ModelVersionListView(APIView):
    """
    GET  /api/analysis/admin/models/       — список всех версий
    POST /api/analysis/admin/models/upload/ — загрузить новую версию
    POST /api/analysis/admin/models/<id>/activate/ — активировать версию
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        versions = ModelVersion.objects.all()
        data = [{
            'id': v.id,
            'version_name': v.version_name,
            'is_active': v.is_active,
            'accuracy': v.accuracy,
            'description': v.description,
            'created_at': v.created_at,
        } for v in versions]
        return Response(data)

    def post(self, request):
        version_name = request.data.get('version_name')
        model_file = request.FILES.get('model_file')
        description = request.data.get('description', '')
        accuracy = request.data.get('accuracy')

        if not version_name or not model_file:
            return Response(
                {'error': 'Укажите version_name и model_file.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if ModelVersion.objects.filter(version_name=version_name).exists():
            return Response(
                {'error': f'Версия "{version_name}" уже существует.'},
                status=status.HTTP_409_CONFLICT
            )

        version = ModelVersion.objects.create(
            version_name=version_name,
            file_path=model_file,
            description=description,
            accuracy=float(accuracy) if accuracy else None,
            is_active=False,
        )
        return Response({
            'message': f'Версия {version_name} загружена.',
            'id': version.id,
        }, status=status.HTTP_201_CREATED)


class ActivateModelView(APIView):
    """POST /api/analysis/admin/models/<id>/activate/"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            version = ModelVersion.objects.get(pk=pk)
        except ModelVersion.DoesNotExist:
            return Response({'error': 'Версия не найдена.'}, status=status.HTTP_404_NOT_FOUND)

        version.is_active = True
        version.save()  # метод save() из модели деактивирует остальные

        return Response({'message': f'Версия {version.version_name} теперь активна.'})
    

class AnalysisByIdView(APIView):
    """GET /api/analysis/status-by-analysis/<analysis_id>/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        try:
            analysis = AnalysisResult.objects.get(
                id=analysis_id,
                oct_image__doctor=request.user,
            )
        except AnalysisResult.DoesNotExist:
            return Response({'error': 'Не найдено.'}, status=status.HTTP_404_NOT_FOUND)

        return Response(AnalysisResultSerializer(analysis).data)