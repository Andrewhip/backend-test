"""
Management команда для создания тестовых товаров.
Использование: python manage.py create_products
"""
from django.core.management.base import BaseCommand
from sales.models import Product, ProductCondition
from decimal import Decimal


class Command(BaseCommand):
    help = 'Создает тестовые товары и условия'

    def handle(self, *args, **options):
        self.stdout.write('Создание товаров...')
        
        # Проверяем есть ли уже товары
        if Product.objects.exists():
            self.stdout.write(self.style.WARNING('Товары уже существуют. Пропускаем создание.'))
            return
        
        # Основные тарифы
        basic = Product.objects.create(
            name='ОЧНО - Базовый (Гость)',
            description='Бесплатное участие',
            category=Product.CATEGORY_PRIMARY,
            price=Decimal('0.00'),
        )
        
        standard = Product.objects.create(
            name='ОЧНО - Стандарт',
            description='Полный доступ + сертификат',
            category=Product.CATEGORY_PRIMARY,
            price=Decimal('5000.00'),
        )
        
        vip = Product.objects.create(
            name='ОЧНО - VIP',
            description='Премиум формат',
            category=Product.CATEGORY_PRIMARY,
            price=Decimal('15000.00'),
        )
        
        # Дополнительные товары
        book = Product.objects.create(
            name='Книга "Репродуктология-2026"',
            description='Научное издание',
            category=Product.CATEGORY_ADDITIONAL,
            price=Decimal('2000.00'),
        )
        
        # Условия
        ProductCondition.objects.create(
            primary_product=vip,
            target_product=book,
            action=ProductCondition.ACTION_DISCOUNT,
            discount_value=Decimal('50.00')
        )
        
        ProductCondition.objects.create(
            primary_product=standard,
            target_product=book,
            action=ProductCondition.ACTION_DISCOUNT,
            discount_value=Decimal('20.00')
        )
        
        self.stdout.write(self.style.SUCCESS(f'✅ Создано товаров: {Product.objects.count()}'))
        self.stdout.write(self.style.SUCCESS(f'✅ Создано условий: {ProductCondition.objects.count()}'))
