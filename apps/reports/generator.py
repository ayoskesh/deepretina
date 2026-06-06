import os
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER


def _register_fonts():
    """Регистрируем Arial с поддержкой кириллицы."""
    # Пути к Arial на Windows
    windows_font_paths = [
        'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/Arial.ttf',
    ]
    arial_bold_paths = [
        'C:/Windows/Fonts/arialbd.ttf',
        'C:/Windows/Fonts/ArialBD.ttf',
    ]

    font_registered = False

    for path in windows_font_paths:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont('Arial', path))
                font_registered = True
                break
            except Exception:
                continue

    for path in arial_bold_paths:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont('Arial-Bold', path))
                break
            except Exception:
                continue

    return font_registered


def generate_pdf_report(analysis):
    """
    Генерирует PDF-отчёт для результата анализа.
    Возвращает путь к созданному файлу.
    """
    _register_fonts()

    reports_dir = os.path.join(settings.MEDIA_ROOT, 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    filename = f'report_{analysis.id}.pdf'
    filepath = os.path.join(reports_dir, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm,
    )

    # Определяем какой шрифт использовать
    main_font      = 'Arial' if 'Arial' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    main_font_bold = 'Arial-Bold' if 'Arial-Bold' in pdfmetrics.getRegisteredFontNames() else 'Helvetica-Bold'

    style_title = ParagraphStyle(
        'Title', fontName=main_font_bold, fontSize=16,
        spaceAfter=12, alignment=TA_CENTER,
    )
    style_heading = ParagraphStyle(
        'Heading', fontName=main_font_bold, fontSize=12,
        spaceAfter=6, spaceBefore=12,
    )
    style_normal = ParagraphStyle(
        'Normal', fontName=main_font, fontSize=10,
        spaceAfter=4, leading=14,
    )
    style_disclaimer = ParagraphStyle(
        'Disclaimer', fontName=main_font, fontSize=8,
        textColor=colors.grey, alignment=TA_CENTER, spaceBefore=20,
    )

    def make_table(data):
        t = Table(data, colWidths=[5*cm, 12*cm])
        t.setStyle(TableStyle([
            ('FONTNAME',        (0, 0), (0, -1), main_font_bold),
            ('FONTNAME',        (1, 0), (1, -1), main_font),
            ('FONTSIZE',        (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING',   (0, 0), (-1, -1), 5),
            ('TOPPADDING',      (0, 0), (-1, -1), 5),
            ('ROWBACKGROUNDS',  (0, 0), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        return t

    elements = []

    # Заголовок
    elements.append(Paragraph('Отчёт анализа снимка ОКТ', style_title))
    elements.append(Spacer(1, 0.5*cm))

    # Информация о враче
    doctor = analysis.oct_image.doctor
    elements.append(Paragraph('Информация о враче', style_heading))
    doctor_data = [
        ['Врач:', doctor.get_full_name() or doctor.username],
        ['Email:', doctor.email or '—'],
    ]
    if hasattr(doctor, 'doctor_profile'):
        p = doctor.doctor_profile
        doctor_data.append(['Специализация:', p.specialization or '—'])
        doctor_data.append(['Номер лицензии:', p.license_number or '—'])
    elements.append(make_table(doctor_data))
    elements.append(Spacer(1, 0.3*cm))

    # Информация о снимке
    elements.append(Paragraph('Информация о снимке', style_heading))
    elements.append(make_table([
        ['ID снимка:',      str(analysis.oct_image.id)],
        ['Глаз:',           analysis.oct_image.get_eye_type_display()],
        ['Формат файла:',   analysis.oct_image.file_format.upper()],
        ['ID пациента:',    analysis.oct_image.patient_id or '—'],
        ['Дата загрузки:',  analysis.oct_image.uploaded_at.strftime('%d.%m.%Y %H:%M')],
    ]))
    elements.append(Spacer(1, 0.3*cm))

    # Результат анализа
    elements.append(Paragraph('Результат анализа', style_heading))
    confidence = analysis.confidence or 0

    result_data = [ 
        ['Статус:',         'Завершено'],
        ['Диагноз:',        analysis.get_pathology_type_display()],
        ['Вероятность:',    f'{confidence:.1f}%'],
        ['Версия модели:',  analysis.model_version.version_name if analysis.model_version else '—'],
        ['Дата анализа:',   analysis.analyzed_at.strftime('%d.%m.%Y %H:%M')],
    ]
    if analysis.doctor_feedback:
        feedback_display = 'Подтверждено врачом' if analysis.doctor_feedback == 'confirmed' else 'Отмечено как ошибка'
        result_data.append(['Оценка врача:', feedback_display])

    t = Table(result_data, colWidths=[5*cm, 12*cm])

    # Цвет уверенности
    if confidence >= 80:
        conf_color = colors.green
    elif confidence >= 60:
        conf_color = colors.orange
    else:
        conf_color = colors.red

    t.setStyle(TableStyle([
        ('FONTNAME',       (0, 0), (0, -1), main_font_bold),
        ('FONTNAME',       (1, 0), (1, -1), main_font),
        ('FONTSIZE',       (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING',  (0, 0), (-1, -1), 5),
        ('TOPPADDING',     (0, 0), (-1, -1), 5),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.whitesmoke, colors.white]),
        ('TEXTCOLOR',      (1, 2), (1, 2), conf_color),
        ('FONTNAME',       (1, 2), (1, 2), main_font_bold),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.5*cm))

    # Heatmap
    if analysis.heatmap_image:
        try:
            heatmap_path = analysis.heatmap_image.path
            if os.path.exists(heatmap_path):
                elements.append(Paragraph('Тепловая карта', style_heading))
                img = Image(heatmap_path, width=12*cm, height=12*cm)
                img.hAlign = 'CENTER'
                elements.append(img)
                elements.append(Spacer(1, 0.3*cm))
        except Exception:
            pass

    # Оригинальный снимок
    if analysis.oct_image.preview_image:
        try:
            preview_path = analysis.oct_image.preview_image.path
            if os.path.exists(preview_path):
                elements.append(Paragraph('Оригинальный снимок', style_heading))
                img = Image(preview_path, width=12*cm, height=12*cm)
                img.hAlign = 'CENTER'
                elements.append(img)
                elements.append(Spacer(1, 0.3*cm))
        except Exception:
            pass

    # Дисклеймер
    elements.append(Paragraph(
        'Данный отчёт сгенерирован автоматически системой DeepRetina. '
        'Результат анализа носит вспомогательный характер и не является медицинским диагнозом. '
        'Окончательное заключение выносит лечащий врач.',
        style_disclaimer
    ))

    doc.build(elements)
    return filepath