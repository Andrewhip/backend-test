import uuid
from django.db import models
from typing import Optional


class ShortLink(models.Model):
    """
    Модель короткой ссылки.
    """
    id = models.UUIDField(
        primary_key=True,           
        default=uuid.uuid4,     
        editable=False,            
    )
    
    # Оригинальная длинная ссылка (куда редиректим)
    original_url = models.URLField(
        max_length=2048,         
        help_text="Полный URL для редиректа",
    )
    
    # Короткий код (то что в URL: /abc123)
    short_code = models.CharField(
        max_length=10,             
        unique=True,             
        db_index=True,
        help_text="Короткий код для URL (например: abc123)",
    )
    

    # Пользователь может передать кастомный алиас вместо генерации
    custom_alias = models.CharField(
        max_length=50,
        blank=True,                 # Поле необязательное
        null=True,                  # Может быть NULL в БД
        unique=True,                # Если задан - должен быть уникальным
        help_text="Кастомный алиас (например: promo2024)",
    )
    
    # UTM метки для аналитики (добавляются к оригинальному URL)
    utm_source = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="UTM source (откуда трафик)",
    )
    
    utm_campaign = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="UTM campaign (название кампании)",
    )
    
    utm_medium = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="UTM medium (тип трафика: email, social, etc)",
    )
    
    # ========== Метаданные ==========
    created_at = models.DateTimeField(
        auto_now_add=True,     
        help_text="Дата и время создания",
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,              # Обновляется при каждом сохранении
        help_text="Дата последнего обновления",
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Активна ли ссылка (можно отключить без удаления)",
    )
    
    def __str__(self) -> str:
        return f"{self.short_code} → {self.original_url[:50]}"
    
    def get_full_url(self) -> str:
        url = self.original_url
        params = []
        if self.utm_source:
            params.append(f"utm_source={self.utm_source}")
        if self.utm_campaign:
            params.append(f"utm_campaign={self.utm_campaign}")
        if self.utm_medium:
            params.append(f"utm_medium={self.utm_medium}")
        
        if params:
            separator = '&' if '?' in url else '?'
            url = f"{url}{separator}{'&'.join(params)}"
        
        return url
    
    def get_click_count(self) -> int:
        """Возвращает количество переходов по этой ссылке"""
        return self.clicks.count()
    
    class Meta:
        """Метаданные модели (настройки)"""
        ordering = ['-created_at']             
        verbose_name = 'Short Link'     
        verbose_name_plural = 'Short Links'  
        indexes = [
            # Дополнительные индексы для оптимизации запросов
            models.Index(fields=['short_code']),
            models.Index(fields=['created_at']),
        ]


class Click(models.Model):
    """
    Модель для хранения статистики переходов по коротким ссылкам.
    
    Каждый переход по короткой ссылке создает запись в этой таблице.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    
    # Связь с короткой ссылкой (ForeignKey = "внешний ключ")
    short_link = models.ForeignKey(
        ShortLink, 
        on_delete=models.CASCADE,
        related_name='clicks',
        help_text="Короткая ссылка по которой кликнули",
    )
    
    # ========== Данные о клике ==========
    clicked_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Когда был клик",
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP адрес пользователя",
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="User-Agent браузера (для определения устройства)",
    )
    
    referer = models.URLField(
        max_length=1024,
        blank=True,
        help_text="Откуда пришел пользователь (referer)",
    )
    
    def __str__(self) -> str:
        return f"Click on {self.short_link.short_code} at {self.clicked_at}"
    
    class Meta:
        ordering = ['-clicked_at']
        verbose_name = 'Click'
        verbose_name_plural = 'Clicks'
        indexes = [
            models.Index(fields=['short_link', '-clicked_at']),
        ]