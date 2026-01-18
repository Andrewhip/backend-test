"""
Инициализация Django проекта с Celery.
"""
# Это гарантирует что Celery приложение всегда импортируется при старте Django
from .celery import app as celery_app

__all__ = ('celery_app',)
