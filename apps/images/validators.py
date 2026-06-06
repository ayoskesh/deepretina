import os


ALLOWED_EXTENSIONS = {'.dcm', '.dicom', '.png', '.jpg', '.jpeg'}
MAX_FILE_SIZE_MB = 100


def validate_oct_file(file):
    """
    Проверяет загружаемый файл:
    - допустимый формат
    - не слишком большой
    Возвращает {'valid': True/False, 'message': '...', 'format': 'dicom/png/jpeg'}
    """
    ext = os.path.splitext(file.name)[1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        return {
            'valid': False,
            'message': f'Недопустимый формат файла "{ext}". '
                       f'Допустимые форматы: DICOM, PNG, JPEG.',
        }

    max_size = MAX_FILE_SIZE_MB * 1024 * 1024
    if file.size > max_size:
        return {
            'valid': False,
            'message': f'Файл слишком большой ({file.size // 1024 // 1024} МБ). '
                       f'Максимум: {MAX_FILE_SIZE_MB} МБ.',
        }

    # Определяем формат
    if ext in ('.dcm', '.dicom'):
        fmt = 'dicom'
    elif ext == '.png':
        fmt = 'png'
    else:
        fmt = 'jpeg'

    return {'valid': True, 'format': fmt, 'message': 'OK'}