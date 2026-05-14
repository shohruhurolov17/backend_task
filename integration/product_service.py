"""
Этап 5, 6, 7: Заполнение характеристик, формирование карточки, загрузка в Ozon
"""
import time
import difflib
from products.models import WBProduct, UploadBatch
from categories.models import OzonCategoryAttribute, OzonAttributeValue, CategoryMapping
from .ozon_client import OzonClient


# ── Сопоставление названий атрибутов WB → Ozon ───────────────────────────────

WB_TO_OZON_ATTR_MAP = {
    'бренд': ['brand', 'бренд'],
    'страна производства': ['country_of_origin', 'страна изготовления', 'страна производства'],
    'материал': ['material', 'материал', 'material_cover'],
    'цвет': ['color', 'цвет'],
    'длина полотна (мм)': ['blade_length', 'длина полотна'],
    'шаг зубьев (мм)': ['tooth_pitch', 'шаг зубьев'],
    'толщина полотна (мм)': ['blade_thickness', 'толщина'],
    'совместимость': ['compatibility', 'совместимость'],
    'тип крепления': ['fastening_type', 'тип крепления'],
    'материал для работы': ['material_to_work', 'для работы с'],
    'набор': ['is_set', 'комплект'],
    'количество предметов в упаковке': ['quantity_in_package', 'количество в упаковке'],
    'тип набора инструментов': ['tool_set_type', 'тип набора'],
    'гарантийный срок': ['warranty_period', 'гарантия'],
    'высота ворса (мм)': ['pile_height', 'высота ворса'],
    'длина валика (мм)': ['roller_length', 'длина валика'],
    'тип валика': ['roller_type', 'тип'],
    'материал шубки валика': ['cover_material', 'материал шубки'],
    'толщина шубки (мм)': ['cover_thickness', 'толщина шубки'],
    'толщина бюгеля (мм)': ['frame_thickness', 'толщина бюгеля'],
}


class AttributeMapper:
    """Сопоставление атрибутов WB ↔ Ozon"""

    def find_ozon_attribute(self, wb_attr_name: str, ozon_attrs):
        """Найти атрибут Ozon по названию WB-атрибута"""
        wb_lower = wb_attr_name.lower().strip()

        # Прямое сопоставление из словаря
        for wb_key, ozon_aliases in WB_TO_OZON_ATTR_MAP.items():
            if wb_lower == wb_key or wb_lower in ozon_aliases:
                for ozon_attr in ozon_attrs:
                    ozon_name_lower = ozon_attr.name.lower()
                    if any(alias in ozon_name_lower for alias in ozon_aliases):
                        return ozon_attr

        # Нечёткое сопоставление
        best_match = None
        best_score = 0
        for ozon_attr in ozon_attrs:
            score = difflib.SequenceMatcher(None, wb_lower, ozon_attr.name.lower()).ratio()
            if score > best_score and score > 0.6:
                best_score = score
                best_match = ozon_attr
        return best_match

    def normalize_value(self, value, ozon_attr):
        """Нормализовать значение под тип атрибута Ozon"""
        if value is None or value == '':
            return None

        value_str = str(value).strip()

        if ozon_attr.type == 'integer':
            try:
                return int(float(value_str.replace(',', '.')))
            except (ValueError, TypeError):
                return None

        if ozon_attr.type == 'decimal':
            try:
                return float(value_str.replace(',', '.'))
            except (ValueError, TypeError):
                return None

        if ozon_attr.type == 'boolean':
            return value_str.lower() in ('да', 'yes', 'true', '1')

        if ozon_attr.type in ('option', 'multiselect'):
            # Поиск подходящего enum-значения
            enum_value = self._match_enum_value(value_str, ozon_attr)
            return enum_value

        return value_str

    def _match_enum_value(self, value_str, ozon_attr):
        """Найти подходящее enum-значение"""
        values_qs = OzonAttributeValue.objects.filter(attribute=ozon_attr)
        val_lower = value_str.lower()

        # Точное совпадение
        exact = values_qs.filter(value__iexact=value_str).first()
        if exact:
            return {'id': exact.value_id, 'value': exact.value}

        # Нечёткое
        best = None
        best_score = 0
        for av in values_qs:
            score = difflib.SequenceMatcher(None, val_lower, av.value.lower()).ratio()
            if score > best_score and score > 0.7:
                best_score = score
                best = av
        if best:
            return {'id': best.value_id, 'value': best.value}
        return None


class ProductCardBuilder:
    """Этап 5 + 6: Заполнение атрибутов и формирование карточки товара Ozon"""

    def __init__(self):
        self.attr_mapper = AttributeMapper()

    def build_card(self, product: WBProduct):
        """Сформировать карточку товара для Ozon API"""
        if not product.ozon_category:
            raise ValueError("Для товара не задана категория Ozon")

        ozon_cat = product.ozon_category
        ozon_attrs = list(OzonCategoryAttribute.objects.filter(ozon_category=ozon_cat))

        # Собираем все WB-атрибуты товара
        wb_attrs = {
            'наименование': product.name,
            'описание': product.description,
            'бренд': product.brand,
            'цвет': product.color,
        }
        wb_attrs.update(product.extra_attributes or {})

        # Сопоставляем атрибуты
        mapped_attributes = []
        for wb_attr_name, wb_value in wb_attrs.items():
            if not wb_value:
                continue
            ozon_attr = self.attr_mapper.find_ozon_attribute(wb_attr_name, ozon_attrs)
            if ozon_attr:
                normalized = self.attr_mapper.normalize_value(wb_value, ozon_attr)
                if normalized is not None:
                    if isinstance(normalized, dict):
                        # enum-значение
                        mapped_attributes.append({
                            'id': ozon_attr.attribute_id,
                            'complex_id': 0,
                            'values': [{'dictionary_value_id': normalized['id'], 'value': normalized['value']}]
                        })
                    else:
                        mapped_attributes.append({
                            'id': ozon_attr.attribute_id,
                            'complex_id': 0,
                            'values': [{'value': str(normalized)}]
                        })

        photos = product.get_photo_list()

        card = {
            'name': product.name[:500],
            'offer_id': product.seller_article[:50],
            'barcode': product.barcode or '',
            'description_category_id': ozon_cat.ozon_id,
            'type_id': ozon_cat.ozon_id,
            'price': '1000',  # тестовая цена
            'old_price': '1200',
            'vat': '0.2',
            'weight': int((product.weight_with_packaging or 0.5) * 1000),  # граммы
            'weight_unit': 'g',
            'dimension_unit': 'mm',
            'depth': int((product.length or 10) * 10),
            'width': int((product.width or 10) * 10),
            'height': int((product.height or 10) * 10),
            'images': photos[:15],
            'attributes': mapped_attributes,
        }

        if product.brand:
            card['vendor'] = product.brand

        return card


class UploadService:
    """Этап 7: Загрузка товаров в Ozon батчами"""

    BATCH_SIZE = 25
    MAX_PRODUCTS = 100

    def __init__(self):
        self.client = OzonClient()
        self.builder = ProductCardBuilder()

    def upload_products(self, product_ids=None):
        """
        Загрузить товары в Ozon.
        Алгоритм: 1 → проверить → 25 → проверить → батчи по 25, максимум 100.
        """
        if product_ids:
            qs = WBProduct.objects.filter(id__in=product_ids, status='ready')
        else:
            qs = WBProduct.objects.filter(status='ready')

        products = list(qs[:self.MAX_PRODUCTS])
        if not products:
            return {'message': 'Нет товаров со статусом ready', 'uploaded': 0}

        results = []

        # Шаг 1: загрузить 1 товар
        first = products[:1]
        result1 = self._upload_batch(first)
        results.append(result1)

        if result1.get('errors'):
            self._fix_errors(first, result1['errors'])

        if len(products) <= 1:
            return {'results': results, 'uploaded': len(first)}

        # Шаг 2: загрузить 25 товаров
        second_batch = products[1:26]
        result25 = self._upload_batch(second_batch)
        results.append(result25)

        if result25.get('errors'):
            self._fix_errors(second_batch, result25['errors'])

        # Шаг 3: остальные батчами по 25
        remaining = products[26:]
        idx = 0
        while idx < len(remaining):
            batch = remaining[idx:idx + self.BATCH_SIZE]
            res = self._upload_batch(batch)
            results.append(res)
            if res.get('errors'):
                self._fix_errors(batch, res['errors'])
            idx += self.BATCH_SIZE
            time.sleep(0.5)  # rate limit

        total_uploaded = sum(r.get('uploaded', 0) for r in results)
        return {'results': results, 'uploaded': total_uploaded}

    def _upload_batch(self, products):
        """Загрузить один батч товаров"""
        items = []
        failed = []
        for product in products:
            try:
                card = self.builder.build_card(product)
                items.append(card)
                product.ozon_card = card
            except Exception as e:
                failed.append({'product_id': product.id, 'error': str(e)})
                product.status = 'error'
                product.ozon_errors = [str(e)]
                product.save()

        if not items:
            return {'uploaded': 0, 'errors': failed}

        # Обновить статус перед загрузкой
        for p in products:
            if p.id not in [f['product_id'] for f in failed]:
                p.status = 'uploading'
                p.save()

        try:
            resp = self.client.import_products(items)
            task_id = resp.get('result', {}).get('task_id')

            # Создаём батч в БД
            batch = UploadBatch.objects.create(
                ozon_task_id=task_id,
                status='processing',
                result=resp,
            )
            batch.products.set(products)

            # Сохранить task_id на товарах
            for p in products:
                if p.id not in [f['product_id'] for f in failed]:
                    p.ozon_task_id = task_id
                    p.status = 'uploaded'
                    p.save()

            return {'uploaded': len(items), 'task_id': task_id, 'errors': failed}

        except Exception as e:
            for p in products:
                p.status = 'error'
                p.ozon_errors = [str(e)]
                p.save()
            return {'uploaded': 0, 'errors': [{'error': str(e)}]}

    def _fix_errors(self, products, errors):
        """Помечаем товары с ошибками"""
        error_map = {e.get('offer_id'): e for e in errors if isinstance(e, dict)}
        for p in products:
            if p.seller_article in error_map:
                p.status = 'error'
                p.ozon_errors = [error_map[p.seller_article]]
                p.save()

    def check_task_status(self, task_id):
        """Проверить статус загрузки"""
        resp = self.client.get_import_status(task_id)
        items = resp.get('result', {}).get('items', [])
        for item in items:
            offer_id = item.get('offer_id')
            status = item.get('status')
            errors = item.get('errors', [])
            try:
                product = WBProduct.objects.get(seller_article=offer_id)
                if status == 'imported':
                    product.status = 'uploaded'
                    product.ozon_product_id = item.get('product_id')
                elif errors:
                    product.status = 'error'
                    product.ozon_errors = errors
                product.save()
            except WBProduct.DoesNotExist:
                pass
        return resp
