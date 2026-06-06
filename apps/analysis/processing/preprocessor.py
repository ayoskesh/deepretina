import cv2
import numpy as np

# Размер который ожидает VGG16 из ноутбука
TARGET_SIZE = (150, 150)


def preprocess(pixel_array):
    """
    Предобработка снимка ОКТ для подачи в VGG16.
    Возвращает numpy array (150, 150, 3), float32, 0.0-1.0
    """
    # Если grayscale — конвертируем в RGB (VGG16 ожидает 3 канала)
    if len(pixel_array.shape) == 2:
        img_rgb = cv2.cvtColor(pixel_array, cv2.COLOR_GRAY2RGB)
    elif pixel_array.shape[2] == 1:
        img_rgb = cv2.cvtColor(pixel_array[:, :, 0], cv2.COLOR_GRAY2RGB)
    else:
        img_rgb = pixel_array.copy()

    # Ресайз до 150x150
    img_resized = cv2.resize(img_rgb, TARGET_SIZE, interpolation=cv2.INTER_LANCZOS4)

    # Нормализация 0.0-1.0
    img_normalized = img_resized.astype(np.float32) / 255.0

    return img_normalized


def prepare_for_inference(preprocessed_array):
    """Добавляет batch dimension: (150,150,3) → (1,150,150,3)"""
    return np.expand_dims(preprocessed_array, axis=0)