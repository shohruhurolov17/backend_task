"""
Этап 2: Импорт товаров из Excel-файлов WB
"""
import re
import openpyxl
from products.models import WBProduct


COLUMN_MAP = {
    'Группа': 'group',
    'Артикул продавца': 'seller_article',
    'Артикул WB': 'wb_article',
    'Наименование': 'name',
    'Категория продавца': 'seller_category',
    'Бренд': 'brand',
    'Описание': 'description',
    'Фото': 'photos',
    'Видео': 'video',
    'Цвет': 'color',
    'Баркод': 'barcode',
    'Вес без упаковки (кг)': 'weight_without_packaging',
    'Вес с упаковкой (кг)': 'weight_with_packaging',
    'Высота упаковки': 'height',
    'Длина упаковки': 'length',
    'Ширина упаковки': 'width',
}

# Атрибуты, которые пойдут в extra_attributes
SKIP_BASIC = set(COLUMN_MAP.keys()) | {
    'Дата окончания действия сертификата/декларации',
    'Дата регистрации сертификата/декларации',
    'Номер декларации соответствия',
    'Номер сертификата соответствия',
    'NTIN', 'Артикул OZON', 'ИКПУ', 'Код упаковки', 'Ставка НДС',
    'Основная информация', 'Размеры и Баркоды', 'Габариты', 'Документы',
    'Дополнительная информация', 'Инструменты', 'Общие характеристики',
    'Цены', 'Материалы', '', None,
}


def clean_value(val):
    if val is None:
        return None
    if isinstance(val, float):
        if val != val:  # NaN
            return None
        return val
    s = str(val).strip()
    return s if s else None


def import_excel(file_path, source_name=''):
    wb_book = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    imported = 0
    errors = []

    for sheet_name in wb_book.sheetnames:
        if sheet_name.lower() in ('инструкция', 'instruction'):
            continue
        ws = wb_book[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue

        # Найти строку с заголовками (ищем "Артикул продавца")
        header_row_idx = None
        headers = []
        for i, row in enumerate(rows):
            row_vals = [str(c).strip() if c is not None else '' for c in row]
            if 'Артикул продавца' in row_vals:
                header_row_idx = i
                headers = row_vals
                break

        if header_row_idx is None:
            continue

        for row in rows[header_row_idx + 1:]:
            if not any(row):
                continue

            row_data = dict(zip(headers, row))
            seller_article = clean_value(row_data.get('Артикул продавца'))
            if not seller_article:
                continue

            # Основные поля
            basic = {}
            for col_name, field_name in COLUMN_MAP.items():
                val = clean_value(row_data.get(col_name))
                if val is not None:
                    # Числовые поля
                    if field_name in ('weight_without_packaging', 'weight_with_packaging',
                                      'height', 'length', 'width'):
                        try:
                            basic[field_name] = float(str(val).replace(',', '.'))
                        except (ValueError, TypeError):
                            pass
                    else:
                        basic[field_name] = val

            # Дополнительные характеристики
            extra = {}
            for col_name, val in row_data.items():
                if col_name in SKIP_BASIC:
                    continue
                cleaned = clean_value(val)
                if cleaned is not None:
                    extra[col_name] = cleaned

            basic['extra_attributes'] = extra
            basic['source_file'] = source_name or file_path
            basic['status'] = 'pending'

            try:
                product, created = WBProduct.objects.update_or_create(
                    seller_article=seller_article,
                    defaults=basic,
                )
                imported += 1
            except Exception as e:
                errors.append({'article': seller_article, 'error': str(e)})

    return {'imported': imported, 'errors': errors}
