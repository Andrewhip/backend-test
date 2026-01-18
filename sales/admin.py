from django.contrib import admin
from django.utils.html import format_html
from .models import Product, ProductCondition, Order, OrderItem


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Админка для товаров"""
    
    list_display = ['name', 'category_badge', 'price', 'is_active', 'created_at']
    list_filter = ['category', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('id', 'name', 'description', 'category', 'price', 'is_active')
        }),
        ('Дополнительные данные', {
            'fields': ('metadata',),
            'classes': ('collapse',),
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
    
    def category_badge(self, obj):
        color = '#28a745' if obj.category == 'primary' else '#17a2b8'
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_category_display()
        )
    category_badge.short_description = 'Категория'


@admin.register(ProductCondition)
class ProductConditionAdmin(admin.ModelAdmin):
    """Админка для условий товаров"""
    
    list_display = ['primary_product', 'action_badge', 'target_product', 'discount_value', 'is_active']
    list_filter = ['action', 'is_active', 'created_at']
    search_fields = ['primary_product__name', 'target_product__name']
    readonly_fields = ['id', 'created_at']
    
    fieldsets = (
        ('Условие', {
            'fields': ('id', 'primary_product', 'action', 'target_product', 'discount_value', 'is_active')
        }),
        ('Метаданные', {
            'fields': ('created_at',),
        }),
    )
    
    def action_badge(self, obj):
        """Цветной бэдж для действия"""
        colors = {
            'show': '#28a745',
            'hide': '#6c757d',
            'block': '#dc3545',
            'discount': '#ffc107',
        }
        color = colors.get(obj.action, '#007bff')
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_action_display()
        )
    action_badge.short_description = 'Действие'


class OrderItemInline(admin.TabularInline):
    """Inline для отображения товаров в заказе"""
    model = OrderItem
    extra = 0
    readonly_fields = ['price_at_purchase', 'final_price', 'discount_percent', 'created_at']
    fields = ['product', 'quantity', 'price_at_purchase', 'final_price', 'discount_percent']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Админка для заказов"""
    
    list_display = ['short_id', 'user_email', 'user_name', 'status_badge', 'total_price', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user_email', 'user_name', 'id']
    readonly_fields = ['id', 'total_price', 'created_at', 'updated_at', 'version']
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Информация о заказе', {
            'fields': ('id', 'status', 'total_price', 'version')
        }),
        ('Данные пользователя', {
            'fields': ('user_email', 'user_name', 'user_phone')
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
    
    def short_id(self, obj):
        return str(obj.id)[:8]
    short_id.short_description = 'ID'
    
    def status_badge(self, obj):
        """Цветной бэдж для статуса"""
        colors = {
            'draft': '#6c757d',
            'pending': '#ffc107',
            'paid': '#28a745',
            'cancelled': '#dc3545',
        }
        color = colors.get(obj.status, '#007bff')
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Статус'
