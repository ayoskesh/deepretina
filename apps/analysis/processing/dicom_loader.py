import os
import numpy as np
import pydicom
from PIL import Image
from django.conf import settings


def load_image(file_path):
    """
    Универсальная загрузка снимка.
    Определяет формат по расширению и возвращает numpy array (H, W) grayscale.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.dcm', '.dicom'):
        return _load_dicom(file_path)
    else:
        return _load_standard_image(file_path)


def _load_dicom(file_path):
    """Читает DICOM файл и возвращает numpy array."""
    dcm = pydicom.dcmread(file_path)
    pixel_array = dcm.pixel_array.astype(np.float32)

    # Применяем DICOM-теги масштабирования (если есть)
    if hasattr(dcm, 'RescaleSlope') and hasattr(dcm, 'RescaleIntercept'):
        pixel_array = pixel_array * float(dcm.RescaleSlope) + float(dcm.RescaleIntercept)

    # Нормализуем в диапазон 0-255
    pixel_min = pixel_array.min()
    pixel_max = pixel_array.max()

    if pixel_max > pixel_min:
        pixel_array = (pixel_array - pixel_min) / (pixel_max - pixel_min) * 255.0
    else:
        pixel_array = np.zeros_like(pixel_array)

    return pixel_array.astype(np.uint8)


def _load_standard_image(file_path):
    """Читает PNG/JPEG и возвращает grayscale numpy array."""
    img = Image.open(file_path).convert('L')  # 'L' = grayscale
    return np.array(img)


def extract_dicom_metadata(file_path):
    """
    Извлекает полезные метаданные из DICOM.
    Возвращает словарь с безопасными (анонимными) полями.
    """
    try:
        dcm = pydicom.dcmread(file_path)
        return {
            # Анонимный ID пациента (не ФИО!)
            'patient_id': str(getattr(dcm, 'PatientID', '')),
            'study_date': str(getattr(dcm, 'StudyDate', '')),
            'modality': str(getattr(dcm, 'Modality', '')),
            'rows': int(getattr(dcm, 'Rows', 0)),
            'columns': int(getattr(dcm, 'Columns', 0)),
        }
    except Exception:
        return {}


def save_preview_png(pixel_array, oct_image_id):
    """
    Сохраняет numpy array как PNG для показа в браузере.
    Возвращает относительный путь (для сохранения в БД).
    """
    preview_dir = os.path.join(settings.MEDIA_ROOT, 'oct_previews')
    os.makedirs(preview_dir, exist_ok=True)

    filename = f'preview_{oct_image_id}.png'
    full_path = os.path.join(preview_dir, filename)

    img = Image.fromarray(pixel_array)
    img.save(full_path, format='PNG')

    # Возвращаем относительный путь (от MEDIA_ROOT)
    return f'oct_previews/{filename}'