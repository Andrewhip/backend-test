"""
Тесты для API shortlinks.
"""
import pytest
from rest_framework.test import APIClient
from shortlinks.models import ShortLink


@pytest.fixture
def api_client():
    """Фикстура для API клиента."""
    return APIClient()


@pytest.fixture
def sample_shortlink():
    """Фикстура для тестовой ссылки."""
    return ShortLink.objects.create(
        original_url="https://example.com",
        short_code="test123"
    )


@pytest.mark.django_db
class TestShortLinkAPI:
    """Тесты API для ShortLink."""
    
    def test_list_shortlinks(self, api_client):
        """Получение списка ссылок."""
        from shortlinks.serializers import ShortLinkSerializer
        s1 = ShortLinkSerializer(data={'original_url': 'https://example1.com'})
        s1.is_valid()
        s1.save()
        s2 = ShortLinkSerializer(data={'original_url': 'https://example2.com'})
        s2.is_valid()
        s2.save()
        
        response = api_client.get('/api/shortlinks/')
        
        assert response.status_code == 200
        assert len(response.data['results']) == 2
    
    def test_create_shortlink(self, api_client):
        """Создание новой ссылки через API."""
        data = {
            'original_url': 'https://test.com',
            'utm_source': 'test'
        }
        
        response = api_client.post('/api/shortlinks/', data, format='json')
        
        assert response.status_code == 201
        assert 'short_code' in response.data
        assert response.data['original_url'] == 'https://test.com'
    
    def test_get_shortlink_detail(self, api_client, sample_shortlink):
        """Получение деталей ссылки."""
        response = api_client.get(f'/api/shortlinks/{sample_shortlink.id}/')
        
        assert response.status_code == 200
        assert response.data['short_code'] == 'test123'
    
    def test_shortlink_stats(self, api_client, sample_shortlink):
        """Получение статистики по ссылке."""
        response = api_client.get(f'/api/shortlinks/{sample_shortlink.id}/stats/')
        
        assert response.status_code == 200
        assert 'total_clicks' in response.data
        assert 'clicks_by_day' in response.data


@pytest.mark.django_db
class TestRedirectView:
    """Тесты редиректа по короткому коду."""
    
    def test_redirect_creates_click(self, api_client):
        """Редирект создает клик в статистике."""
        link = ShortLink.objects.create(
            original_url="https://example.com",
            short_code="redirect1"
        )
        
        initial_clicks = link.get_click_count()
        
        response = api_client.get('/redirect1/')
        
        assert response.status_code == 302
        assert response.url == "https://example.com"
        
        link.refresh_from_db()
        assert link.get_click_count() == initial_clicks + 1
    
    def test_redirect_with_utm_parameters(self, api_client):
        """Редирект с UTM-параметрами."""
        link = ShortLink.objects.create(
            original_url="https://example.com",
            short_code="utm123",
            utm_source="test",
            utm_campaign="test_campaign"
        )
        
        response = api_client.get('/utm123/')
        
        assert response.status_code == 302
        assert "utm_source=test" in response.url
        assert "utm_campaign=test_campaign" in response.url
