"""
Celery задачи для асинхронной обработки операций с короткими ссылками.
"""
from celery import shared_task
from django.core.files.base import ContentFile
from .models import ShortLink
from .serializers import ShortLinkSerializer
from .utils import import_excel
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_excel_import(self, file_content: bytes, filename: str):
    """
    Асинхронная обработка импорта Excel файла.
    
    Args:
        file_content: Содержимое файла в байтах
        filename: Имя файла
    
    Returns:
        dict: Результат импорта с количеством созданных ссылок
    """
    try:
        # Создаём файловый объект из байтов
        file = ContentFile(file_content, name=filename)
        
        # Парсим Excel
        links_data = import_excel(file)
        
        created_links = []
        failed_links = []
        
        # Создаём ссылки по одной с валидацией
        for idx, link_data in enumerate(links_data):
            try:
                serializer = ShortLinkSerializer(data=link_data)
                if serializer.is_valid():
                    serializer.save()
                    created_links.append(serializer.data)
                else:
                    failed_links.append({
                        'row': idx + 2, 
                        'url': link_data.get('original_url'),
                        'errors': serializer.errors
                    })
            except Exception as e:
                failed_links.append({
                    'row': idx + 2,
                    'url': link_data.get('original_url'),
                    'error': str(e)
                })
        
        result = {
            'status': 'completed',
            'total': len(links_data),
            'created': len(created_links),
            'failed': len(failed_links),
            'failed_details': failed_links
        }
        
        logger.info(f"Excel import completed: {result['created']}/{result['total']} links created")
        
        return result
        
    except Exception as exc:
        logger.error(f"Excel import failed: {exc}")
        # Повторяем попытку через 60 секунд
        raise self.retry(exc=exc, countdown=60)


@shared_task
def cleanup_inactive_links():
    """
    Периодическая задача для очистки неактивных ссылок.
    Можно настроить через Celery Beat.
    """
    from datetime import timedelta
    from django.utils import timezone
    
    # Удаляем ссылки неактивные более 1 года без кликов
    threshold = timezone.now() - timedelta(days=365)
    
    old_links = ShortLink.objects.filter(
        is_active=False,
        updated_at__lt=threshold,
        clicks__isnull=True
    )
    
    count = old_links.count()
    old_links.delete()
    
    logger.info(f"Cleaned up {count} inactive links")
    
    return {'deleted': count}
