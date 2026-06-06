from rest_framework import serializers
from apps.analysis.models import OCTImage, AnalysisResult


class OCTImageSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    analysis_status = serializers.CharField(source='analysis.status', read_only=True, default='pending')

    class Meta:
        model = OCTImage
        fields = ['id', 'original_image', 'preview_image', 'file_format',
                  'eye_type', 'patient_id', 'uploaded_at', 'doctor_name', 'analysis_status']
        read_only_fields = ['id', 'uploaded_at', 'doctor_name', 'preview_image', 'file_format']


class UploadOCTSerializer(serializers.Serializer):
    """Сериализатор специально для загрузки — принимает файл и параметры."""
    image_file = serializers.FileField()
    eye_type = serializers.ChoiceField(choices=['od', 'os', 'both'], default='od')
    patient_id = serializers.CharField(required=False, default='', max_length=100)


class AnalysisResultSerializer(serializers.ModelSerializer):
    pathology_display = serializers.CharField(
        source='get_pathology_type_display', read_only=True
    )
    model_version_name = serializers.CharField(
        source='model_version.version_name', read_only=True
    )
    oct_image_preview = serializers.ImageField(
        source='oct_image.preview_image', read_only=True
    )
    has_pdf = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisResult
        fields = [
            'id', 'status', 'pathology_type', 'pathology_display',
            'confidence', 'heatmap_image', 'analysis_coordinates',
            'doctor_feedback', 'analyzed_at', 'model_version_name',
            'oct_image_preview', 'has_pdf', 'error_message',
        ]

    def get_has_pdf(self, obj):
        return hasattr(obj, 'pdf_report')