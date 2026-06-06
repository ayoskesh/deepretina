from celery import shared_task
from django.core.files.base import ContentFile
from django.utils import timezone  # <-- ВОТ ЭТОТ ИМПОРТ МЫ ДОБАВИЛИ
import traceback

from apps.analysis.models import OCTImage, AnalysisResult, ModelVersion
from apps.analysis.processing.dicom_loader import load_image, save_preview_png
from apps.analysis.processing.preprocessor import preprocess
from apps.analysis.processing.neural_network_handler import run_inference
from apps.analysis.processing.heatmap_generator import generate_and_save_heatmap


@shared_task(bind=True)
def analyze_oct_image(self, oct_image_id):
    """Celery задача анализа снимка"""
    print(f'[{self.request.id}] Запуск анализа снимка {oct_image_id}')
    
    # Инициализируем переменную вне блока try, чтобы в блоке except 
    # не выбросило NameError, если база данных не ответит сразу
    analysis = None 
    
    try:
        oct_image = OCTImage.objects.get(id=oct_image_id)
        analysis = oct_image.analysis
        analysis.status = 'processing'
        analysis.save()

        # Шаг 1: загрузка
        print('[1] Шаг 1: загрузка снимка...')
        pixel_array = load_image(oct_image.original_image.path)

        # Шаг 2: превью
        print('[2] Шаг 2: сохранение превью...')
        preview_path = save_preview_png(pixel_array, oct_image.id)
        oct_image.preview_image.name = preview_path
        oct_image.save()

        # Шаг 3: предобработка
        print('[3] Шаг 3: предобработка...')
        preprocessed = preprocess(pixel_array)

        # Шаг 4: инференс
        print('[4] Шаг 4: инференс...')
        model_version = ModelVersion.objects.get(is_active=True)
        result = run_inference(preprocessed, model_version.file_path.path, analysis_id=oct_image_id)

        # Шаг 5: сохранение результатов
        print('[5] Шаг 5: сохранение результатов...')
        analysis.pathology_type = result['pathology']
        analysis.confidence = result['confidence']
        analysis.model_version = model_version
        analysis.status = 'completed'
        
        # Сохраняем heatmap_path (очищая от возможного дублирования media/)
        if result.get('heatmap_path'):
            clean_path = result['heatmap_path'].replace('media/', '').lstrip('/')
            analysis.heatmap_image.name = clean_path
        
        # Теперь timezone импортирован и ошибки не будет
        analysis.analyzed_at = timezone.now()
        analysis.save()

        print('[6] Анализ завершён!')

    except Exception as e:
        print(f'✗ Ошибка анализа: {e}')
        # Выводим полный стек ошибки в консоль Celery, чтобы увидеть, где ИМЕННО падает cv2
        traceback.print_exc() 
        
        if analysis:
            analysis.status = 'error'
            analysis.error_message = str(e)
            analysis.save()