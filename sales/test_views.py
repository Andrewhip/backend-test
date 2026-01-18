"""
Тесты для API sales.
"""
import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from sales.models import Product, ProductCondition, Order


@pytest.fixture
def api_client():
    """Фикстура для API клиента."""
    return APIClient()


@pytest.fixture
def sample_products():
    """Фикстура с тестовыми продуктами."""
    vip = Product.objects.create(
        name="VIP Package",
        price=Decimal("15000"),
        category=Product.CATEGORY_PRIMARY
    )
    
    book = Product.objects.create(
        name="Book",
        price=Decimal("2000"),
        category=Product.CATEGORY_ADDITIONAL
    )
    
    # Создаем условие: VIP -> Книга со скидкой 50%
    ProductCondition.objects.create(
        primary_product=vip,
        target_product=book,
        action=ProductCondition.ACTION_DISCOUNT,
        discount_value=50
    )
    
    return {'vip': vip, 'book': book}


@pytest.mark.django_db
class TestProductAPI:
    """Тесты API для Product."""
    
    def test_list_products(self, api_client, sample_products):
        """Получение списка товаров."""
        response = api_client.get('/api/sales/products/')
        
        assert response.status_code == 200
        assert len(response.data['results']) == 2
    
    def test_get_product_detail(self, api_client, sample_products):
        """Получение деталей товара."""
        vip = sample_products['vip']
        response = api_client.get(f'/api/sales/products/{vip.id}/')
        
        assert response.status_code == 200
        assert response.data['name'] == "VIP Package"
        assert Decimal(response.data['price']) == Decimal("15000")
    
    def test_products_with_conditions(self, api_client, sample_products):
        """Получение товаров с условиями."""
        vip = sample_products['vip']
        
        response = api_client.get(
            f'/api/sales/products/with_conditions/?selected={vip.id}'
        )
        
        assert response.status_code == 200
        products = response.data['additional_products']  
        # Находим книгу в результатах
        book = next((p for p in products if p['name'] == 'Book'), None)
        assert book is not None
        assert book['discount_percent'] == 50
        assert Decimal(book['final_price']) == Decimal("1000")  


@pytest.mark.django_db
class TestOrderAPI:
    """Тесты API для Order."""
    
    def test_create_order_without_discount(self, api_client):
        """Создание заказа без скидки."""
        product = Product.objects.create(
            name="Simple Product",
            price=Decimal("1000")
        )
        
        data = {
            'user_email': 'test@example.com',
            'user_name': 'Test User',
            'user_phone': '+79991234567',
            'items': [
                {'product_id': str(product.id), 'quantity': 2}
            ]
        }
        
        response = api_client.post('/api/sales/orders/', data, format='json')
        
        assert response.status_code == 201
        assert response.data['user_email'] == 'test@example.com'
        assert len(response.data['items']) == 1
    
    def test_create_order_with_discount(self, api_client, sample_products):
        """Создание заказа с автоматической скидкой."""
        vip = sample_products['vip']
        book = sample_products['book']
        
        data = {
            'user_email': 'test@example.com',
            'user_name': 'Test User',
            'user_phone': '+79991234567',
            'items': [
                {'product_id': str(vip.id), 'quantity': 1},
                {'product_id': str(book.id), 'quantity': 1}
            ]
        }
        
        response = api_client.post('/api/sales/orders/', data, format='json')
        
        assert response.status_code == 201
        
        # Проверяем что скидка применилась
        book_item = next(
            (item for item in response.data['items'] if item['product_name'] == 'Book'),
            None
        )
        
        assert book_item is not None
        assert Decimal(book_item['discount_percent']) == Decimal("50.00")
        assert Decimal(book_item['final_price']) == Decimal("1000.00")  
    
    def test_list_orders(self, api_client):
        """Получение списка заказов."""
        Order.objects.create(
            user_email='test1@example.com',
            user_name='User 1'
        )
        Order.objects.create(
            user_email='test2@example.com',
            user_name='User 2'
        )
        
        response = api_client.get('/api/sales/orders/')
        
        assert response.status_code == 200
        assert len(response.data['results']) == 2
