"""
Настройка админки для коротких ссылок.
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import ShortLink, Click


@admin.register(ShortLink)
class ShortLinkAdmin(admin.ModelAdmin):
    """Админка для управления короткими ссылками"""
    
    list_display = ['short_code', 'original_url_short', 'click_count', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['short_code', 'original_url', 'custom_alias']
    readonly_fields = ['id', 'created_at', 'updated_at', 'click_count']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('id', 'original_url', 'short_code', 'custom_alias', 'is_active')
        }),
        ('UTM метки', {
            'fields': ('utm_source', 'utm_campaign', 'utm_medium'),
            'classes': ('collapse',)
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at', 'click_count'),
        }),
    )
    
    def original_url_short(self, obj):
        """Показываем первые 50 символов URL"""
        return obj.original_url[:50] + '...' if len(obj.original_url) > 50 else obj.original_url
    original_url_short.short_description = 'Original URL'
    
    def click_count(self, obj):
        """Показываем количество кликов"""
        count = obj.get_click_count()
        return format_html('<b>{}</b>', count)
    click_count.short_description = 'Clicks'


@admin.register(Click)
class ClickAdmin(admin.ModelAdmin):
    """Админка для просмотра статистики кликов"""
    
    list_display = ['short_link', 'clicked_at', 'ip_address', 'user_agent_short']
    list_filter = ['clicked_at']
    search_fields = ['short_link__short_code', 'ip_address']
    readonly_fields = ['id', 'short_link', 'clicked_at', 'ip_address', 'user_agent', 'referer']
    
    def user_agent_short(self, obj):
        """Показываем первые 50 символов User-Agent"""
        return obj.user_agent[:50] + '...' if len(obj.user_agent) > 50 else obj.user_agent
    user_agent_short.short_description = 'User Agent'
    
    def has_add_permission(self, request):
        """Запрещаем создавать клики вручную"""
        return False