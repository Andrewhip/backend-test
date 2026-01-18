"""
API views для системы продаж.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from decimal import Decimal
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import Product, ProductCondition, Order, OrderItem
from .serializers import (
    ProductSerializer, ProductConditionSerializer,
    OrderSerializer, CreateOrderSerializer
)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    
    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='selected',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='UUID выбранных основных товаров через запятую (например: uuid1,uuid2)',
                required=False
            )
        ],
        description='Получить товары с учетом выбранных основных товаров. Применяет условия: показывает/скрывает/применяет скидки.'
    )
    @action(detail=False, methods=['get'])
    def with_conditions(self, request):
        """
        Получить товары с учетом выбранных основных товаров.
        
        GET /api/sales/products/with_conditions/?selected=<uuid1>,<uuid2>
        
        Применяет условия: показывает/скрывает/применяет скидки к доп. товарам.
        """
        selected_ids = request.query_params.get('selected', '').split(',')
        selected_ids = [sid.strip() for sid in selected_ids if sid.strip()]
        
        # Получаем все товары
        primary_products = Product.objects.filter(category=Product.CATEGORY_PRIMARY, is_active=True)
        additional_products = Product.objects.filter(category=Product.CATEGORY_ADDITIONAL, is_active=True)
        
        # Применяем условия к дополнительным товарам
        additional_with_conditions = []
        for product in additional_products:
            product_data = ProductSerializer(product).data
            product_data['available'] = True
            product_data['visible'] = True
            product_data['discount_percent'] = 0
            product_data['original_price'] = product.price
            product_data['final_price'] = product.price
            
            # Проверяем условия
            for primary_id in selected_ids:
                conditions = ProductCondition.objects.filter(
                    primary_product_id=primary_id,
                    target_product=product,
                    is_active=True
                )
                
                for condition in conditions:
                    if condition.action == ProductCondition.ACTION_HIDE:
                        product_data['visible'] = False
                    elif condition.action == ProductCondition.ACTION_SHOW:
                        product_data['visible'] = True
                    elif condition.action == ProductCondition.ACTION_BLOCK:
                        product_data['available'] = False
                    elif condition.action == ProductCondition.ACTION_DISCOUNT:
                        discount = condition.discount_value or Decimal('0')
                        product_data['discount_percent'] = float(discount)
                        product_data['final_price'] = float(product.price * (1 - discount / 100))
            
            additional_with_conditions.append(product_data)
        
        return Response({
            'primary_products': ProductSerializer(primary_products, many=True).data,
            'additional_products': additional_with_conditions
        })


class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet для заказов.
    
    GET /api/sales/orders/ - список заказов
    POST /api/sales/orders/ - создать заказ
    GET /api/sales/orders/{id}/ - детали заказа
    """
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    
    def create(self, request):
        """Создание заказа с применением условий (ТЗ п.2.4)"""
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        # Создаем заказ
        order = Order.objects.create(
            user_email=data['user_email'],
            user_name=data['user_name'],
            user_phone=data.get('user_phone', ''),
            status=Order.STATUS_DRAFT
        )
        
        # Собираем выбранные основные товары
        primary_product_ids = []
        
        # Создаем позиции заказа
        for item_data in data['items']:
            product = get_object_or_404(Product, id=item_data['product_id'])
            quantity = int(item_data.get('quantity', 1))
            
            # Сохраняем ID основных товаров
            if product.category == Product.CATEGORY_PRIMARY:
                primary_product_ids.append(str(product.id))
            
            # Применяем условия для дополнительных товаров
            final_price = product.price
            discount_percent = Decimal('0')
            
            if product.category == Product.CATEGORY_ADDITIONAL:
                # Ищем условия
                for primary_id in primary_product_ids:
                    conditions = ProductCondition.objects.filter(
                        primary_product_id=primary_id,
                        target_product=product,
                        action=ProductCondition.ACTION_DISCOUNT,
                        is_active=True
                    )
                    
                    for condition in conditions:
                        if condition.discount_value:
                            discount_percent = max(discount_percent, condition.discount_value)
                
                # Применяем скидку
                if discount_percent > 0:
                    final_price = product.price * (1 - discount_percent / 100)
            
            # Создаем позицию заказа
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price_at_purchase=product.price,
                final_price=final_price,
                discount_percent=discount_percent
            )
        
        # Пересчитываем итоговую сумму
        order.save()
        
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)