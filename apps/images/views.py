import os
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.analysis.models import OCTImage, AnalysisResult
from apps.images.serializers import UploadOCTSerializer, OCTImageSerializer
from apps.images.validators import validate_oct_file


class UploadOCTView(APIView):
    """
    POST /api/images/upload/
    Принимает снимок ОКТ, валидирует и сохраняет.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = UploadOCTSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        image_file = serializer.validated_data['image_file']

        # Валидация файла: формат и базовая проверка
        validation_result = validate_oct_file(image_file)
        if not validation_result['valid']:
            return Response(
                {'error': validation_result['message']},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Сохраняем снимок в БД
        oct_image = OCTImage.objects.create(
            doctor=request.user,
            original_image=image_file,
            file_format=validation_result['format'],
            eye_type=serializer.validated_data['eye_type'],
            patient_id=serializer.validated_data.get('patient_id', ''),
        )

        # Сразу создаём запись результата анализа со статусом "в очереди"
        AnalysisResult.objects.create(
            oct_image=oct_image,
            status='pending',
        )

        return Response({
            'message': 'Снимок загружен успешно.',
            'oct_image_id': oct_image.id,
            'file_format': oct_image.file_format,
        }, status=status.HTTP_201_CREATED)