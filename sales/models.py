import uuid
from django.db import models
from decimal import Decimal


class Product(models.Model):
    CATEGORY_PRIMARY = 'primary'      # Основные (форматы участия)
    CATEGORY_ADDITIONAL = 'additional'  # Дополнительные (спецпроекты, книги)
    
    CATEGORY_CHOICES = [
        (CATEGORY_PRIMARY, 'Основной'),
        (CATEGORY_ADDITIONAL, 'Дополнительный'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255, help_text="Название товара")
    description = models.TextField(blank=True, help_text="Описание товара")
    
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_PRIMARY,
        help_text="Тип товарной позиции",
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Базовая цена товара",
    )
    
    is_active = models.BooleanField(default=True, help_text="Доступен для заказа")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Дополнительные данные (для расширения без миграций)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Дополнительные данные (формат, время и т.д.)",
    )
    
    def __str__(self) -> str:
        return f"{self.name} ({self.get_category_display()})"
    
    class Meta:
        ordering = ['category', 'name']
        verbose_name = 'Product'
        verbose_name_plural = 'Products'


class ProductCondition(models.Model):
    """
    Условия для управления отображением/поведением товаров (ТЗ п.2.4).
    
    Пример:
    - Если выбран "VIP билет" → показать "VIP ужин"
    - Если выбран "Стандарт" → скрыть "VIP зону"
    - Если выбран "Ранняя регистрация" → скидка 20% на доп. товары
    """
    
    ACTION_SHOW = 'show'        # Показать дополнительный товар
    ACTION_HIDE = 'hide'        # Скрыть дополнительный товар
    ACTION_BLOCK = 'block'      # Заблокировать (видно, но нельзя выбрать)
    ACTION_DISCOUNT = 'discount'  # Применить скидку
    
    ACTION_CHOICES = [
        (ACTION_SHOW, 'Показать'),
        (ACTION_HIDE, 'Скрыть'),
        (ACTION_BLOCK, 'Заблокировать'),
        (ACTION_DISCOUNT, 'Скидка'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Основной товар (триггер)
    primary_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='conditions_as_primary',
        help_text="При выборе этого товара...",
    )
    
    # Целевой товар (на который влияет условие)
    target_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='conditions_as_target',
        help_text="...применить действие к этому товару",
    )
    
    # Действие
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        help_text="Что сделать с целевым товаром",
    )
    
    # Значение скидки (для action=discount)
    discount_value = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Процент скидки (например, 20.00 для 20%)",
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self) -> str:
        if self.action == self.ACTION_DISCOUNT:
            return f"{self.primary_product.name} → {self.get_action_display()} {self.discount_value}% на {self.target_product.name}"
        return f"{self.primary_product.name} → {self.get_action_display()} {self.target_product.name}"
    
    class Meta:
        verbose_name = 'Product Condition'
        verbose_name_plural = 'Product Conditions'
        unique_together = ['primary_product', 'target_product', 'action']


class Order(models.Model):
    """Заказ пользователя"""
    
    STATUS_DRAFT = 'draft'      # Черновик (в процессе оформления)
    STATUS_PENDING = 'pending'   # Ожидает оплаты
    STATUS_PAID = 'paid'        # Оплачен
    STATUS_CANCELLED = 'cancelled'  # Отменен
    
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Черновик'),
        (STATUS_PENDING, 'Ожидает оплаты'),
        (STATUS_PAID, 'Оплачен'),
        (STATUS_CANCELLED, 'Отменен'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Данные пользователя (гостевой заказ без регистрации)
    user_email = models.EmailField(help_text="Email для связи")
    user_name = models.CharField(max_length=255, help_text="Имя пользователя")
    user_phone = models.CharField(max_length=20, blank=True, help_text="Телефон")
    
    # Товары (через промежуточную таблицу OrderItem)
    products = models.ManyToManyField(Product, through='OrderItem')
    
    # Финансы
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Итоговая сумма заказа",
    )
    
    # Статус
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
    )
    
    # Метаданные
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Для версионности 
    version = models.IntegerField(default=1, help_text="Версия заказа")
    
    def __str__(self) -> str:
        return f"Order {self.id} - {self.user_email} ({self.get_status_display()})"
    
    def calculate_total(self) -> Decimal:
        """Пересчитать итоговую сумму с учетом скидок"""
        total = sum(item.final_price * item.quantity for item in self.items.all())
        return Decimal(str(total))
    
    def save(self, *args, **kwargs):
        """При сохранении пересчитываем сумму"""
        if self.pk:  # Если объект уже существует
            self.total_price = self.calculate_total()
        super().save(*args, **kwargs)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'


class OrderItem(models.Model):
    """Товар в заказе (промежуточная таблица для ManyToMany)"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    
    quantity = models.PositiveIntegerField(default=1, help_text="Количество")
    
    # Цена на момент покупки (может отличаться от текущей цены товара)
    price_at_purchase = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Цена товара на момент добавления в заказ",
    )
    
    # Финальная цена (с учетом скидок)
    final_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Цена с учетом скидок",
    )
    
    # Примененная скидка
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Процент примененной скидки",
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self) -> str:
        return f"{self.product.name} x{self.quantity} in Order {self.order.id}"
    
    def save(self, *args, **kwargs):
        """При сохранении копируем цену товара если не задана"""
        if not self.price_at_purchase:
            self.price_at_purchase = self.product.price
        if not self.final_price:
            self.final_price = self.price_at_purchase
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
        unique_together = ['order', 'product']  # Один товар один раз в заказе