"""
Утилиты для работы с Excel и QR-кодами.
"""
import io
import qrcode
import qrcode.image.svg
from openpyxl import Workbook, load_workbook
from django.http import HttpResponse
from typing import List
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from .models import ShortLink


def generate_qr_svg(url: str) -> str:
    """
    Генерирует QR-код в формате SVG (ТЗ п.1.5).
    
    Args:
        url: URL для кодирования
    
    Returns:
        SVG строка
    """
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(url, image_factory=factory)
    
    # Получаем SVG как строку
    stream = io.BytesIO()
    img.save(stream)
    svg_data = stream.getvalue().decode('utf-8')
    
    return svg_data


def generate_qr_pdf(url: str) -> Drawing:
    """
    Генерирует QR-код для вставки в PDF (ТЗ п.1.5).
    
    Args:
        url: URL для кодирования
    
    Returns:
        Drawing объект для PDF
    """
    qr = QrCodeWidget(url)
    qr.barWidth = 40 * mm
    qr.barHeight = 40 * mm
    
    d = Drawing(45 * mm, 45 * mm)
    d.add(qr)
    
    return d


def import_excel(file) -> List[dict]:
    """
    Импорт ссылок из Excel файла (ТЗ п.1.2).
    
    Ожидаемый формат:
    | original_url | custom_alias | utm_source | utm_campaign | utm_medium |
    
    Args:
        file: Загруженный файл
    
    Returns:
        Список словарей с данными для создания ссылок
    """
    wb = load_workbook(file)
    ws = wb.active
    
    links_data = []
    
    # Пропускаем заголовок (первая строка)
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0]:  # Если нет URL - пропускаем
            continue
        
        link_data = {
            'original_url': row[0],
            'custom_alias': row[1] if len(row) > 1 and row[1] else None,
            'utm_source': row[2] if len(row) > 2 and row[2] else None,
            'utm_campaign': row[3] if len(row) > 3 and row[3] else None,
            'utm_medium': row[4] if len(row) > 4 and row[4] else None,
        }
        links_data.append(link_data)
    
    return links_data


def export_excel(short_links: List[ShortLink], include_qr: bool = False) -> HttpResponse:
    """
    Экспорт ссылок в Excel (ТЗ п.1.5).
    
    Args:
        short_links: Список коротких ссылок
        include_qr: Добавлять ли столбец с QR-кодами (SVG)
    
    Returns:
        HTTP ответ с Excel файлом
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Short Links"
    
    # Заголовки
    headers = ['original_url', 'short_code', 'custom_alias', 'utm_source', 'utm_campaign', 'utm_medium', 'full_short_url', 'clicks']
    if include_qr:
        headers.append('qr_code_svg')
    
    ws.append(headers)
    
    # Данные
    for link in short_links:
        full_url = f"http://example.com/{link.short_code}"  # TODO: использовать реальный домен
        
        row = [
            link.original_url,
            link.short_code,
            link.custom_alias or '',
            link.utm_source or '',
            link.utm_campaign or '',
            link.utm_medium or '',
            full_url,
            link.get_click_count(),
        ]
        
        if include_qr:
            qr_svg = generate_qr_svg(full_url)
            row.append(qr_svg)
        
        ws.append(row)
    
    # Сохраняем в память
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    # Возвращаем как HTTP ответ
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=shortlinks.xlsx'
    
    return response


def export_pdf_with_qr(short_links: List[ShortLink]) -> HttpResponse:
    """
    Экспорт ссылок в PDF с QR-кодами (ТЗ п.1.5).
    
    Args:
        short_links: Список коротких ссылок
    
    Returns:
        HTTP ответ с PDF файлом
    """
    buffer = io.BytesIO()
    
    # Создаём PDF документ
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    # Заголовок
    title = Paragraph("<b>Короткие ссылки с QR-кодами</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Таблица с данными
    data = [['Short Code', 'Original URL', 'Clicks', 'QR Code']]
    
    for link in short_links:
        full_url = f"http://example.com/{link.short_code}"
        
        # Генерируем QR-код для этой ссылки
        qr_drawing = generate_qr_pdf(full_url)
        
        data.append([
            link.short_code,
            Paragraph(link.original_url[:50] + '...' if len(link.original_url) > 50 else link.original_url, styles['Normal']),
            str(link.get_click_count()),
            qr_drawing
        ])
    
    # Создаём таблицу
    table = Table(data, colWidths=[60*mm, 80*mm, 20*mm, 50*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(table)
    
    # Генерируем PDF
    doc.build(elements)
    
    buffer.seek(0)
    
    # Возвращаем как HTTP ответ
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename=shortlinks_qr.pdf'
    
    return response
