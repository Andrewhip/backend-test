"""
API views для коротких ссылок.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser
from django.shortcuts import get_object_or_404, redirect
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta

from .models import ShortLink, Click
from .serializers import ShortLinkSerializer, ClickSerializer
from .utils import import_excel, export_excel, generate_qr_svg, export_pdf_with_qr
from .tasks import process_excel_import


class ShortLinkViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления короткими ссылками.
    
    Endpoints:
    - GET /api/shortlinks/ - список ссылок
    - POST /api/shortlinks/ - создать ссылку
    - GET /api/shortlinks/{id}/ - детали ссылки
    - PUT /api/shortlinks/{id}/ - обновить ссылку
    - DELETE /api/shortlinks/{id}/ - удалить ссылку
    - GET /api/shortlinks/{id}/stats/ - статистика кликов
    """
    
    queryset = ShortLink.objects.all()
    serializer_class = ShortLinkSerializer
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """
        Статистика переходов по ссылке (ТЗ п.1.7).
        
        GET /api/shortlinks/{id}/stats/
        """
        short_link = self.get_object()
        clicks = short_link.clicks.all()
        
        # Общая статистика
        total_clicks = clicks.count()
        
        # Клики по дням (последние 7 дней)
        seven_days_ago = timezone.now() - timedelta(days=7)
        clicks_by_day = clicks.filter(clicked_at__gte=seven_days_ago).extra(
            select={'day': 'date(clicked_at)'}
        ).values('day').annotate(count=Count('id')).order_by('day')
        
        # Последние 10 кликов
        recent_clicks = ClickSerializer(clicks[:10], many=True).data
        
        return Response({
            'short_link': ShortLinkSerializer(short_link).data,
            'total_clicks': total_clicks,
            'clicks_by_day': list(clicks_by_day),
            'recent_clicks': recent_clicks,
        })
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser])
    def import_excel(self, request):
        """
        Импорт ссылок из Excel (ТЗ п.1.2).
        Поддерживает синхронный и асинхронный режимы (ТЗ п.1.6).
        
        POST /api/shortlinks/import_excel/
        POST /api/shortlinks/import_excel/?async=true  # Для больших файлов
        """
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'File is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Проверяем нужна ли асинхронная обработка (для больших файлов)
        use_async = request.query_params.get('async', 'false').lower() == 'true'
        
        if use_async:
            # Асинхронная обработка через Celery (ТЗ п.1.6 - большие файлы)
            try:
                file_content = file.read()
                task = process_excel_import.delay(file_content, file.name)
                
                return Response({
                    'status': 'processing',
                    'task_id': task.id,
                    'message': 'File is being processed in background. Use task_id to check status.'
                }, status=status.HTTP_202_ACCEPTED)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Синхронная обработка (для небольших файлов)
            try:
                links_data = import_excel(file)
                created_links = []
                
                for link_data in links_data:
                    serializer = ShortLinkSerializer(data=link_data)
                    if serializer.is_valid():
                        serializer.save()
                        created_links.append(serializer.data)
                
                return Response({
                    'created_count': len(created_links),
                    'links': created_links
                }, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def export_excel(self, request):
        """
        Экспорт ссылок в Excel с QR-кодами SVG (ТЗ п.1.5).
        
        GET /api/shortlinks/export_excel/?include_qr=true
        """
        include_qr = request.query_params.get('include_qr', 'false').lower() == 'true'
        short_links = self.get_queryset()
        
        return export_excel(short_links, include_qr=include_qr)
    
    @action(detail=False, methods=['get'])
    def export_pdf(self, request):
        """
        Экспорт ссылок в PDF с QR-кодами (ТЗ п.1.5).
        
        GET /api/shortlinks/export_pdf/
        """
        short_links = self.get_queryset()[:50]  # Ограничиваем для PDF
        
        return export_pdf_with_qr(short_links)


@api_view(['GET'])
def redirect_view(request, short_code: str):
    """
    Редирект по короткому коду + регистрация клика.
    
    GET /{short_code}/ → редирект на original_url
    """
    short_link = get_object_or_404(ShortLink, short_code=short_code, is_active=True)
    
    # Регистрируем клик
    Click.objects.create(
        short_link=short_link,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        referer=request.META.get('HTTP_REFERER', ''),
    )
    
    # Редирект на полный URL (с UTM параметрами)
    return redirect(short_link.get_full_url())


def get_client_ip(request) -> str:
    """Получить IP адрес клиента"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip