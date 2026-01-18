from rest_framework import serializers
from .models import ShortLink, Click
import random
import string


class ClickSerializer(serializers.ModelSerializer):
    """Сериализатор для статистики кликов"""
    
    class Meta:
        model = Click
        fields = ['id', 'clicked_at', 'ip_address', 'user_agent', 'referer']
        read_only_fields = ['id', 'clicked_at']


class ShortLinkSerializer(serializers.ModelSerializer):
    """Сериализатор для коротких ссылок"""
    click_count = serializers.SerializerMethodField()
    full_url = serializers.SerializerMethodField()
    
    class Meta:
        model = ShortLink
        fields = [
            'id', 'original_url', 'short_code', 'custom_alias',
            'utm_source', 'utm_campaign', 'utm_medium',
            'is_active', 'created_at', 'updated_at',
            'click_count', 'full_url'
        ]
        read_only_fields = ['id', 'short_code', 'created_at', 'updated_at']
    
    def get_click_count(self, obj) -> int:
        """Количество переходов"""
        return obj.get_click_count()
    
    def get_full_url(self, obj) -> str:
        """URL с UTM параметрами"""
        return obj.get_full_url()
    
    def create(self, validated_data):
        """Генерируем short_code если не указан custom_alias"""
        if not validated_data.get('custom_alias'):
            validated_data['short_code'] = self._generate_code()
        else:
            validated_data['short_code'] = validated_data['custom_alias']
        
        return super().create(validated_data)
    
    def _generate_code(self, length=6) -> str:
        """Генерирует случайный короткий код"""
        characters = string.ascii_letters + string.digits
        while True:
            code = ''.join(random.choice(characters) for _ in range(length))
            # Проверяем уникальность
            if not ShortLink.objects.filter(short_code=code).exists():
                return code