from rest_framework import serializers
from .models import Product, ProductCondition, Order, OrderItem
from decimal import Decimal


class ProductSerializer(serializers.ModelSerializer):
    """Сериализатор для товаров"""
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'category', 'price', 'is_active', 'metadata', 'created_at']
        read_only_fields = ['id', 'created_at']


class ProductConditionSerializer(serializers.ModelSerializer):
    """Сериализатор для условий"""
    
    class Meta:
        model = ProductCondition
        fields = ['id', 'primary_product', 'target_product', 'action', 'discount_value', 'is_active']
        read_only_fields = ['id']


class OrderItemSerializer(serializers.ModelSerializer):
    """Сериализатор для позиций заказа"""
    
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price_at_purchase', 'final_price', 'discount_percent']
        read_only_fields = ['id', 'price_at_purchase', 'final_price', 'discount_percent']


class OrderSerializer(serializers.ModelSerializer):
    """Сериализатор для заказов"""
    
    items = OrderItemSerializer(many=True, read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'user_email', 'user_name', 'user_phone', 'total_price', 'status', 'version', 'items', 'created_at']
        read_only_fields = ['id', 'total_price', 'version', 'created_at']


class CreateOrderSerializer(serializers.Serializer):
    """Сериализатор для создания заказа с применением условий"""
    
    user_email = serializers.EmailField()
    user_name = serializers.CharField(max_length=255)
    user_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    items = serializers.ListField(
        child=serializers.DictField(child=serializers.CharField())
    )
    
    def validate_items(self, value):
        """Проверка формата items"""
        for item in value:
            if 'product_id' not in item:
                raise serializers.ValidationError("Each item must have 'product_id'")
            if 'quantity' not in item:
                item['quantity'] = 1
        return value