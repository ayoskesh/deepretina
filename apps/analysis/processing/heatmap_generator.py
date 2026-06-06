import cv2
import numpy as np
import os
from pathlib import Path
from django.conf import settings


def generate_and_save_heatmap(original_image_array, heatmap_mask, analysis_id):
    """
    Генерирует и сохраняет heatmap. Исправлена проблема с Windows-путями.
    """
    try:
        print(f"\n{'='*60}")
        print(f"[HEATMAP DEBUG] Начало генерации для analysis_id={analysis_id}")
        
        # Создаём папку
        heatmaps_dir = Path(settings.MEDIA_ROOT) / 'heatmaps'
        heatmaps_dir.mkdir(parents=True, exist_ok=True)
        print(f"[OK] Папка: {heatmaps_dir}")
        
        # Убеждаемся что исходное изображение RGB
        if len(original_image_array.shape) == 2:
            original_rgb = cv2.cvtColor(original_image_array, cv2.COLOR_GRAY2RGB)
        else:
            original_rgb = original_image_array.copy()
        print(f"[OK] Исходное изображение: {original_rgb.shape}, dtype: {original_rgb.dtype}")
        
        # Конвертируем в 8-bit
        if original_rgb.dtype == np.float32 or original_rgb.dtype == np.float64:
            original_8bit = (original_rgb * 255).astype(np.uint8)
        else:
            original_8bit = original_rgb.astype(np.uint8)
        print(f"[OK] Конвертировано в uint8: {original_8bit.dtype}")
        
        # Маска в 8-bit
        heatmap_8bit = (heatmap_mask * 255).astype(np.uint8)
        print(f"[OK] Маска в uint8: {heatmap_8bit.dtype}")
        
        # Применяем цветовую карту
        heatmap_colored = cv2.applyColorMap(heatmap_8bit, cv2.COLORMAP_JET)
        print(f"[OK] Цветовая карта применена: {heatmap_colored.dtype}")
        
        # Наложение (cv2.addWeighted требует одинаковые типы)
        # Убедимся что обе матрицы uint8
        original_8bit = original_8bit.astype(np.uint8)
        heatmap_colored = heatmap_colored.astype(np.uint8)
        
        alpha = 0.5
        overlay = cv2.addWeighted(original_8bit, 1 - alpha, heatmap_colored, alpha, 0)
        print(f"[OK] Наложение: {overlay.dtype}")
        
        # Убедимся что это BGR (не RGB) для cv2.imwrite
        # Если original_8bit был RGB (из нашего преобразования), 
        # то нам нужно сначала конвертировать в BGR
        if original_rgb is original_image_array or len(original_image_array.shape) == 3:
            # Наш исходный был RGB, поэтому overlay тоже RGB
            # cv2.imwrite требует BGR, поэтому конвертируем
            overlay = cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR)
            print(f"[OK] Конвертирован RGB -> BGR")
        
        # Проверяем типы перед сохранением
        print(f"[DEBUG] Перед cv2.imwrite:")
        print(f"  - overlay dtype: {overlay.dtype}")
        print(f"  - overlay shape: {overlay.shape}")
        print(f"  - overlay min/max: {overlay.min()}/{overlay.max()}")
        
        # Сохраняем файл через pathlib (правильно работает с путями на Windows)
        filename = f'heatmap_{analysis_id}.png'
        filepath = heatmaps_dir / filename
        
        print(f"[DEBUG] Путь для сохранения: {filepath}")
        
        # На Windows pathlib.Path работает лучше
        # Конвертируем Path в строку для cv2.imwrite
        filepath_str = str(filepath)
        print(f"[DEBUG] Строковый путь: {filepath_str}")
        
        # Альтернатива: используем imencode + write вместо imwrite
        # Это часто работает лучше на Windows
        success, encoded = cv2.imencode('.png', overlay)
        
        if not success:
            print(f"[ERROR] cv2.imencode вернул False")
            return None
        
        with open(filepath_str, 'wb') as f:
            f.write(encoded.tobytes())
        
        print(f"[OK] Файл сохранён через write (вместо imwrite)")
        
        # Проверяем размер
        file_size = filepath.stat().st_size
        print(f"[OK] Размер файла: {file_size} байт")
        
        relative_path = f'heatmaps/{filename}'
        print(f"[OK] Возвращаем: {relative_path}")
        print(f"{'='*60}\n")
        return relative_path
        
    except Exception as e:
        print(f"[CRITICAL ERROR] {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return None