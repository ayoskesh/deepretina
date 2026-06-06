import os
import numpy as np
import cv2
# 4 класса из ноутбука: {0: 'Normal', 1: 'CNV', 2: 'DME', 3: 'DRUSEN'}
# Маппинг на коды патологий в нашей БД
PATHOLOGY_CLASSES = {
    0: 'normal',   # Normal
    1: 'amd_wet',  # CNV (хориоидальная неоваскуляризация = влажная ВМД)
    2: 'dmo',      # DME (диабетический макулярный отёк)
    3: 'amd_dry',  # DRUSEN (друзы = сухая ВМД)
}

# Глобальная переменная — модель загружается один раз при старте
_model = None
_model_path = None


def run_inference(preprocessed_array, model_path, analysis_id=None):
    """
    analysis_id нужен для сохранения heatmap файла
    """
    return _run_keras(preprocessed_array, model_path, analysis_id)

def _run_keras(array, model_path, analysis_id=None):
    global _model, _model_path

    try:
        import tensorflow as tf

        if _model is None or _model_path != model_path:
            print(f'Загружаем модель: {model_path}')
            _model = tf.keras.models.load_model(model_path)
            _model_path = model_path

        input_data = np.expand_dims(array, axis=0).astype(np.float32)
        predictions = _model.predict(input_data, verbose=0)
        class_probs = predictions[0]

        pathology_idx = int(np.argmax(class_probs))
        confidence = float(np.max(class_probs)) * 100

        # Генерируем Grad-CAM и сохраняем heatmap
        segmentation_mask, heatmap_path = _generate_gradcam(array, _model, pathology_idx, analysis_id)

        return {
            'pathology': PATHOLOGY_CLASSES.get(pathology_idx, 'other'),
            'confidence': round(confidence, 2),
            'segmentation_mask': segmentation_mask,
            'heatmap_path': heatmap_path,  # добавляем путь!
        }

    except ImportError:
        print('tensorflow не установлен')
        return _run_mock(array)
    except Exception as e:
        print(f'✗ Ошибка инференса: {e}')
        return _run_mock(array)


def _generate_gradcam(array, model, class_idx, analysis_id=None):
    """
    Grad-CAM — показывает какие области снимка повлияли на решение.
    Генерирует и сохраняет файл heatmap.
    """
    try:
        import tensorflow as tf
        from .heatmap_generator import generate_and_save_heatmap

        # Ищем последний свёрточный слой VGG16
        last_conv_layer = None
        for layer in reversed(model.layers):
            if hasattr(layer, 'filters'):  # Conv2D слой
                last_conv_layer = layer.name
                break

        if last_conv_layer is None:
            print('⚠️  Conv-слой не найден, используем простую маску')
            return _make_simple_mask(array), None

        # Создаём модель которая возвращает активации и выход
        grad_model = tf.keras.models.Model(
            inputs=model.inputs,
            outputs=[
                model.get_layer(last_conv_layer).output,
                model.output
            ]
        )

        input_tensor = tf.cast(np.expand_dims(array, axis=0), tf.float32)

        with tf.GradientTape() as tape:
            conv_outputs, predictions = grad_model(input_tensor)
            loss = predictions[:, class_idx]

        # Градиенты
        grads = tape.gradient(loss, conv_outputs)
        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

        conv_outputs = conv_outputs[0]
        heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
        heatmap = tf.squeeze(heatmap).numpy()

        # Нормализуем маску
        heatmap = np.maximum(heatmap, 0)
        if heatmap.max() > 0:
            heatmap = heatmap / heatmap.max()

        # Масштабируем до размера входного изображения
        h, w = array.shape[:2]
        heatmap_resized = cv2.resize(heatmap, (w, h))
        heatmap_resized = heatmap_resized.astype(np.float32)

        # Сохраняем файл heatmap если передан analysis_id
        heatmap_path = None
        if analysis_id:
            heatmap_path = generate_and_save_heatmap(array, heatmap_resized, analysis_id)

        return heatmap_resized, heatmap_path

    except Exception as e:
        print(f'✗ Grad-CAM ошибка: {e}')
        return _make_simple_mask(array), None


def _make_simple_mask(array):
    """Простая маска если Grad-CAM не сработал."""
    import cv2
    if len(array.shape) == 3:
        gray = cv2.cvtColor((array * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    else:
        gray = (array * 255).astype(np.uint8)
    mask = gray.astype(np.float32) / 255.0
    return cv2.GaussianBlur(mask, (31, 31), 0)


def _run_mock(array):
    """Заглушка на случай если TensorFlow недоступен."""
    print('⚠️  Используется mock — TensorFlow недоступен')
    h = array.shape[0] if len(array.shape) >= 1 else 150
    w = array.shape[1] if len(array.shape) >= 2 else 150
    mask = np.zeros((h, w), dtype=np.float32)
    cy, cx = h // 2, w // 2
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - cx)**2 + (y - cy)**2)
    mask[dist <= 40] = 1.0
    import cv2
    mask = cv2.GaussianBlur(mask, (31, 31), 0)
    return {
        'pathology': 'normal',
        'confidence': 91.5,
        'segmentation_mask': mask,
    }