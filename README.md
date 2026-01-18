# URL Shortener & Sales System

Система сокращения ссылок и управления продажами с динамическими условиями.

## 🚀 Технологии

- **Python 3.13** - язык программирования
- **Django 6.0** - веб-фреймворк
- **Django REST Framework** - REST API
- **PostgreSQL 16** - база данных (production)
- **SQLite** - база данных (development)
- **Docker & Docker Compose** - контейнеризация
- **Poetry** - управление зависимостями
- **OpenAPI/Swagger** - документация API

## 📦 Функциональность

### 1. URL Shortener (Сокращение ссылок)
- ✅ Создание коротких ссылок с автогенерацией кода
- ✅ Кастомные алиасы для ссылок
- ✅ UTM-метки (source, campaign, medium)
- ✅ Редирект по короткой ссылке с трекингом
- ✅ Статистика переходов (IP, User-Agent, Referer)
- ✅ Импорт ссылок из Excel (синхронный/асинхронный)
- ✅ Экспорт ссылок в Excel с QR-кодами (SVG)
- ✅ Экспорт ссылок в PDF с QR-кодами
- ✅ Celery для асинхронной обработки больших файлов (тысячи строк)
- ✅ REST API со всеми операциями

### 2. Sales System (Система продаж)
- ✅ Каталог товаров с категориями (основной/дополнительный)
- ✅ Динамические условия для товаров:
  - Показать/скрыть товар
  - Заблокировать покупку
  - Применить скидку
- ✅ Создание заказов для гостей (без авторизации)
- ✅ Автоматическое применение скидок при оформлении
- ✅ Версионность условий (изменения не влияют на старые заказы)
- ✅ REST API со всеми операциями

## 🛠️ Установка и запуск

### Вариант 1: Локальная разработка (SQLite)

1. **Клонировать репозиторий**
```bash
git clone https://github.com/Andrewhip/backend-test.git
cd backend-test
```

2. **Установить зависимости через Poetry**
```bash
# Установка Poetry (если нет)
pip install poetry

# Установка зависимостей проекта
poetry install
```

3. **Применить миграции**
```bash
poetry run python manage.py migrate
```

4. **Создать суперпользователя**
```bash
poetry run python manage.py createsuperuser
```

5. **Создать тестовые данные**
```bash
poetry run python manage.py create_products
```

6. **Запустить сервер**
```bash
poetry run python manage.py runserver
```

Сервер будет доступен по адресу: http://127.0.0.1:8000/

### Вариант 2: Docker (PostgreSQL)

1. **Запустить все сервисы**
```bash
docker-compose up --build
```

Docker Compose автоматически:
- Создаст PostgreSQL базу данных
- Применит миграции
- Создаст тестовые продукты
- Запустит Django сервер на порту 8000
- Запустит Redis (для будущего Celery)

Сервер будет доступен по адресу: http://localhost:8000/

2. **Создать суперпользователя (для Docker)**
```bash
docker-compose exec web python manage.py createsuperuser
```

3. **Остановить контейнеры**
```bash
docker-compose down
```

4. **Остановить и удалить данные**
```bash
docker-compose down -v
```

## 📚 API Документация

### Swagger UI
Интерактивная документация доступна по адресу:
- http://127.0.0.1:8000/api/schema/swagger-ui/

### ReDoc
Альтернативная документация:
- http://127.0.0.1:8000/api/schema/redoc/

### OpenAPI Schema
JSON схема:
- http://127.0.0.1:8000/api/schema/

## 🔗 API Endpoints

### Shortlinks (Короткие ссылки)

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/shortlinks/` | Список всех ссылок |
| POST | `/api/shortlinks/` | Создать новую ссылку |
| GET | `/api/shortlinks/{id}/` | Детали ссылки |
| PUT | `/api/shortlinks/{id}/` | Обновить ссылку |
| DELETE | `/api/shortlinks/{id}/` | Удалить ссылку |
| GET | `/api/shortlinks/{id}/stats/` | Статистика по ссылке |
| POST | `/api/shortlinks/import_excel/` | Импорт из Excel (синхронный) |
| POST | `/api/shortlinks/import_excel/?async=true` | Импорт из Excel (асинхронный, для больших файлов) |
| GET | `/api/shortlinks/export_excel/` | Экспорт в Excel (SVG QR) |
| GET | `/api/shortlinks/export_pdf/` | Экспорт в PDF (QR-коды) |
| GET | `/{short_code}/` | Редирект по короткому коду |

### Sales (Продажи)

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/sales/products/` | Список товаров |
| GET | `/api/sales/products/{id}/` | Детали товара |
| GET | `/api/sales/products/with_conditions/` | Товары с условиями |
| GET | `/api/sales/orders/` | Список заказов |
| POST | `/api/sales/orders/` | Создать заказ |
| GET | `/api/sales/orders/{id}/` | Детали заказа |

## 📋 Примеры запросов

### Создание короткой ссылки
```bash
curl -X POST http://localhost:8000/api/shortlinks/ \
  -H "Content-Type: application/json" \
  -d '{
    "original_url": "https://example.com",
    "custom_alias": "my-link",
    "utm_source": "telegram",
    "utm_campaign": "winter2024"
  }'
```

### Экспорт ссылок с QR-кодами
```bash
curl -X GET "http://localhost:8000/api/shortlinks/export_excel/?include_qr=true" \
  --output links.xlsx
```

### Создание заказа с автоскидкой
```bash
curl -X POST http://localhost:8000/api/sales/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_email": "test@example.com",
    "user_name": "Test User",
    "user_phone": "+79991234567",
    "items": [
      {"product_id": "uuid-vip-product", "quantity": 1},
      {"product_id": "uuid-book-product", "quantity": 1}
    ]
  }'
```

## 🎨 Админ-панель

Доступ к админке: http://localhost:8000/admin/

Возможности:
- Управление ссылками и просмотр кликов
- Управление товарами и условиями
- Просмотр заказов с расчётными скидками
- Цветные бейджи для статусов

## 🗂️ Структура проекта

```
backend-test/
├── config/              # Настройки Django
│   ├── settings.py      # Основные настройки
│   ├── urls.py          # Главный роутинг
│   └── wsgi.py          # WSGI конфигурация
├── shortlinks/          # Приложение сокращения ссылок
│   ├── models.py        # Модели ShortLink, Click
│   ├── serializers.py   # DRF сериализаторы
│   ├── views.py         # API views + redirect
│   ├── utils.py         # Excel/QR утилиты
│   └── admin.py         # Админка
├── sales/               # Приложение продаж
│   ├── models.py        # Модели Product, Order, ProductCondition
│   ├── serializers.py   # DRF сериализаторы
│   ├── views.py         # API views с бизнес-логикой
│   ├── admin.py         # Админка
│   └── management/
│       └── commands/
│           └── create_products.py  # Команда создания тестовых данных
├── Dockerfile           # Docker образ
├── docker-compose.yml   # Оркестрация сервисов
├── pyproject.toml       # Poetry зависимости
└── README.md            # Документация
```

## 🔧 Настройки окружения

### Переменные окружения для Docker

```env
# Database
DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=backend_test
DATABASE_USER=django_user
DATABASE_PASSWORD=django_password
DATABASE_HOST=db
DATABASE_PORT=5432

# Django
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
SECRET_KEY=your-secret-key
```

## 🧪 Тестирование

```bash
# Локально
poetry run pytest

# В Docker
docker-compose exec web pytest
```

## 📊 Особенности реализации

### UUID Primary Keys
Все модели используют UUID вместо автоинкремента для:
- Безопасности (непредсказуемые ID)
- Распределённых систем
- Избежания коллизий

### Type Hints
Весь код с полными аннотациями типов (Python 3.13+)

### Бизнес-логика условий
- ProductCondition связывает primary товар → target товар
- Поддерживает действия: show/hide/block/discount
- При создании заказа автоматически применяются скидки
- Версионность: OrderItem хранит цены на момент покупки

### QR-коды в SVG
- Векторный формат (масштабируется без потери качества)
- Встраивается в Excel как текст
- Легко конвертируется в PNG/PDF

## 🚀 Развитие проекта

### TODO
- [ ] Rate limiting для API
- [ ] Аутентификация через JWT
- [ ] WebSocket для real-time статистики
- [ ] CI/CD pipeline (GitHub Actions)
- [ ] Мониторинг и алертинг
- [ ] Кэширование запросов


