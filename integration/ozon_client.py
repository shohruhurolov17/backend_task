"""
Ozon Seller API client
"""
import requests
from django.conf import settings


class OzonClient:
    def __init__(self):
        self.base_url = settings.OZON_BASE_URL
        self.headers = {
            'Client-Id': str(settings.OZON_CLIENT_ID),
            'Api-Key': settings.OZON_API_KEY,
            'Content-Type': 'application/json',
        }

    def _post(self, endpoint, data):
        url = f"{self.base_url}{endpoint}"
        resp = requests.post(url, json=data, headers=self.headers, timeout=30)
        resp.raise_for_status()
        return resp.json()

    # ─── Этап 1: Категории Ozon ───────────────────────────────────────────────

    def get_category_tree(self, category_id=0, language='RU'):
        """Получить дерево категорий Ozon"""
        return self._post('/v1/description-category/tree', {
            'category_id': category_id,
            'language': language,
        })

    def get_category_attributes(self, category_id, type_id, language='RU'):
        """Получить атрибуты категории"""
        return self._post('/v1/description-category/attribute', {
            'category_id': category_id,
            'type_id': type_id,
            'language': language,
        })

    def get_attribute_values(self, category_id, type_id, attribute_id, language='RU',
                              last_value_id=0, limit=1000):
        """Получить список допустимых значений enum-атрибута"""
        return self._post('/v1/description-category/attribute/values', {
            'attribute_id': attribute_id,
            'category_id': category_id,
            'type_id': type_id,
            'language': language,
            'last_value_id': last_value_id,
            'limit': limit,
        })

    # ─── Этап 6/7: Загрузка товаров ──────────────────────────────────────────

    def import_products(self, items):
        """
        Загрузить товары в Ozon.
        items — список словарей с полями карточки товара.
        Возвращает task_id.
        """
        return self._post('/v3/product/import', {'items': items})

    def get_import_status(self, task_id):
        """Проверить статус задачи загрузки"""
        return self._post('/v1/product/import/info', {'task_id': task_id})

    def get_product_info(self, product_id=None, sku=None, offer_id=None):
        """Получить информацию о товаре"""
        body = {}
        if product_id:
            body['product_id'] = product_id
        if sku:
            body['sku'] = sku
        if offer_id:
            body['offer_id'] = offer_id
        return self._post('/v2/product/info', body)
