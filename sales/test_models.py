import pytest
from decimal import Decimal
from sales.models import Product, ProductCondition, Order, OrderItem


@pytest.mark.django_db
class TestProductModel:
    """Тесты модели Product."""
    
    def test_create_product(self):
        """Создание товара."""
        product = Product.objects.create(
            name="Test Product",
            price=Decimal("1000.00"),
            category=Product.CATEGORY_PRIMARY
        )
        
        assert product.name == "Test Product"
        assert product.price == Decimal("1000.00")
        assert product.is_active is True
    
    def test_product_categories(self):
        """Проверка категорий товара."""
        primary = Product.objects.create(
            name="Primary",
            price=Decimal("5000"),
            category=Product.CATEGORY_PRIMARY
        )
        
        additional = Product.objects.create(
            name="Additional",
            price=Decimal("2000"),
            category=Product.CATEGORY_ADDITIONAL
        )
        
        assert primary.category == Product.CATEGORY_PRIMARY
        assert additional.category == Product.CATEGORY_ADDITIONAL


@pytest.mark.django_db
class TestProductCondition:
    """Тесты модели ProductCondition."""
    
    def test_create_discount_condition(self):
        """Создание условия со скидкой."""
        primary = Product.objects.create(
            name="VIP",
            price=Decimal("10000"),
            category=Product.CATEGORY_PRIMARY
        )
        
        target = Product.objects.create(
            name="Book",
            price=Decimal("2000"),
            category=Product.CATEGORY_ADDITIONAL
        )
        
        condition = ProductCondition.objects.create(
            primary_product=primary,
            target_product=target,
            action=ProductCondition.ACTION_DISCOUNT,
            discount_value=50
        )
        
        assert condition.discount_value == 50
        assert condition.action == ProductCondition.ACTION_DISCOUNT


@pytest.mark.django_db
class TestOrderModel:
    """Тесты модели Order."""
    
    def test_create_order(self):
        """Создание заказа."""
        order = Order.objects.create(
            user_email="test@example.com",
            user_name="Test User",
            user_phone="+79991234567"
        )
        
        assert order.status == Order.STATUS_DRAFT  
        assert order.user_email == "test@example.com"
    
    def test_order_calculate_total(self):
        """Расчет общей суммы заказа."""
        order = Order.objects.create(
            user_email="test@example.com",
            user_name="Test"
        )
        
        product1 = Product.objects.create(
            name="Product 1",
            price=Decimal("1000")
        )
        
        product2 = Product.objects.create(
            name="Product 2",
            price=Decimal("2000")
        )
        
        OrderItem.objects.create(
            order=order,
            product=product1,
            quantity=2,
            price_at_purchase=Decimal("1000"),
            final_price=Decimal("1000")
        )
        
        OrderItem.objects.create(
            order=order,
            product=product2,
            quantity=1,
            price_at_purchase=Decimal("2000"),
            final_price=Decimal("2000")
        )
        
        total = order.calculate_total()
        assert total == Decimal("4000")  


@pytest.mark.django_db
class TestOrderItemModel:
    """Тесты модели OrderItem."""
    
    def test_orderitem_auto_prices(self):
        """Автозаполнение цен в OrderItem."""
        order = Order.objects.create(
            user_email="test@example.com",
            user_name="Test"
        )
        
        product = Product.objects.create(
            name="Product",
            price=Decimal("1500")
        )
        
        item = OrderItem.objects.create(
            order=order,
            product=product,
            quantity=1
        )
        
        # Цены должны автоматически заполниться
        assert item.price_at_purchase == Decimal("1500")
        assert item.final_price == Decimal("1500")
        assert item.discount_percent == 0
