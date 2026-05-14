"""
Этап 1, 2, 3: Получение и сопоставление категорий WB ↔ Ozon
"""
import difflib
from categories.models import OzonCategory, WBCategory, CategoryMapping, OzonCategoryAttribute, OzonAttributeValue
from .ozon_client import OzonClient


class CategoryService:

    def __init__(self):
        self.client = OzonClient()

    # ── Этап 1: Загрузить дерево категорий Ozon ──────────────────────────────

    def sync_ozon_categories(self):
        """Загрузить/обновить дерево категорий Ozon из API"""
        resp = self.client.get_category_tree()
        result = resp.get('result', [])
        saved = self._save_ozon_tree(result, parent=None)
        return {'synced': saved}

    def _save_ozon_tree(self, nodes, parent):
        count = 0
        for node in nodes:
            obj, _ = OzonCategory.objects.update_or_create(
                ozon_id=node['description_category_id'],
                defaults={
                    'name': node['category_name'],
                    'parent': parent,
                    'full_path': f"{parent.full_path} → {node['category_name']}" if parent else node['category_name'],
                }
            )
            count += 1
            children = node.get('children', [])
            if children:
                count += self._save_ozon_tree(children, parent=obj)
        return count

    # ── Этап 4: Загрузить атрибуты категории Ozon ────────────────────────────

    def sync_category_attributes(self, ozon_category_id):
        """Загрузить атрибуты для заданной категории Ozon"""
        try:
            ozon_cat = OzonCategory.objects.get(ozon_id=ozon_category_id)
        except OzonCategory.DoesNotExist:
            return {'error': 'Category not found'}

        resp = self.client.get_category_attributes(
            category_id=ozon_category_id,
            type_id=ozon_cat.ozon_id,
        )
        attributes = resp.get('result', [])
        saved = 0
        for attr_data in attributes:
            attr, _ = OzonCategoryAttribute.objects.update_or_create(
                ozon_category=ozon_cat,
                attribute_id=attr_data['id'],
                defaults={
                    'name': attr_data.get('name', ''),
                    'description': attr_data.get('description', ''),
                    'type': attr_data.get('type', 'string'),
                    'is_required': attr_data.get('is_required', False),
                    'is_collection': attr_data.get('is_collection', False),
                }
            )
            saved += 1
            # Если атрибут имеет enum-значения — загружаем их
            if attr_data.get('type') in ('option', 'multiselect'):
                self._sync_attribute_values(ozon_cat, attr)
        return {'synced': saved}

    def _sync_attribute_values(self, ozon_cat, attribute):
        last_id = 0
        while True:
            resp = self.client.get_attribute_values(
                category_id=ozon_cat.ozon_id,
                type_id=ozon_cat.ozon_id,
                attribute_id=attribute.attribute_id,
                last_value_id=last_id,
                limit=1000,
            )
            values = resp.get('result', [])
            for v in values:
                OzonAttributeValue.objects.update_or_create(
                    attribute=attribute,
                    value_id=v['id'],
                    defaults={'value': v.get('value', '')}
                )
            if not resp.get('has_next') or not values:
                break
            last_id = values[-1]['id']

    # ── Этап 3: Сопоставление категорий WB ↔ Ozon ────────────────────────────

    def match_categories(self, wb_category_name: str):
        """
        Найти наилучшую Ozon-категорию для WB-категории.
        Использует нечёткое сравнение строк + поиск по ключевым словам.
        Возвращает список кандидатов с оценкой схожести.
        """
        # Нормализуем
        wb_name_lower = wb_category_name.lower()
        candidates = []

        # Простой keyword-based match сначала
        keyword_map = {
            'полотна для сабельных пил': ['пилки', 'полотна', 'пильные'],
            'наборы инструментов': ['наборы', 'инструменты', 'набор'],
            'валики малярные': ['валики', 'малярные', 'окраска'],
        }

        ozon_categories = OzonCategory.objects.all()
        for ozon_cat in ozon_categories:
            ozon_name_lower = ozon_cat.full_path.lower()
            ratio = difflib.SequenceMatcher(None, wb_name_lower, ozon_name_lower).ratio()
            candidates.append({
                'ozon_category': ozon_cat,
                'score': ratio,
            })

        candidates.sort(key=lambda x: x['score'], reverse=True)
        return candidates[:5]

    def create_mapping(self, wb_category_name, ozon_category_id, is_manual=True):
        """Создать/обновить сопоставление категорий"""
        wb_cat, _ = WBCategory.objects.get_or_create(
            name=wb_category_name,
            defaults={'full_path': wb_category_name}
        )
        ozon_cat = OzonCategory.objects.get(ozon_id=ozon_category_id)
        mapping, created = CategoryMapping.objects.update_or_create(
            wb_category=wb_cat,
            defaults={
                'ozon_category': ozon_cat,
                'is_manual': is_manual,
                'confidence': 1.0 if is_manual else 0.8,
            }
        )
        return mapping

    def get_mapping_for_wb(self, wb_category_name):
        """Получить сопоставление для WB-категории"""
        try:
            wb_cat = WBCategory.objects.get(name=wb_category_name)
            mapping = CategoryMapping.objects.filter(wb_category=wb_cat).order_by('-confidence').first()
            return mapping
        except WBCategory.DoesNotExist:
            return None
