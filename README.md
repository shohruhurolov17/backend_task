# WB → Ozon Integration (Django REST Framework)

Wildberries товarlarini Ozon'ga API orqali yuklash tizimi.

## O'rnatish

```bash
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## API Endpointlar

### Mahsulotlar
| Method | URL | Tavsif |
|--------|-----|--------|
| GET | `/api/products/` | Barcha mahsulotlar ro'yxati |
| GET | `/api/products/?status=pending` | Status bo'yicha filter |
| POST | `/api/products/import-excel/` | Excel fayldan import (multipart) |
| POST | `/api/products/{id}/assign_category/` | Ozon kategoriya biriktirish |
| POST | `/api/products/{id}/build_card/` | Ozon kartochkasi yaratish |
| POST | `/api/products/build_all_cards/` | Barcha mapped mahsulotlar uchun kartochka |
| POST | `/api/products/upload_to_ozon/` | Ozon'ga yuklash (1→25→batches) |
| GET | `/api/products/check_upload_status/?task_id=123` | Yuklash statusini tekshirish |

### Kategoriyalar
| Method | URL | Tavsif |
|--------|-----|--------|
| POST | `/api/categories/ozon/sync/` | Etap 1: Ozon kategoriyalarini yuklash |
| GET | `/api/categories/ozon/tree/` | Kategoriyalar daraxti |
| POST | `/api/categories/ozon/{id}/sync_attributes/` | Etap 4: Atributlarni yuklash |
| GET | `/api/categories/wb/` | WB kategoriyalari |
| POST | `/api/categories/mappings/auto_match/` | Etap 3: Avtomatik moslashtirish |
| POST | `/api/categories/mappings/create_mapping/` | Moslashtirish yaratish |

### Yuklash batches
| Method | URL | Tavsif |
|--------|-----|--------|
| GET | `/api/batches/` | Barcha batch'lar |
| POST | `/api/batches/{id}/check_status/` | Batch statusini yangilash |

## Ishlatish tartibi (7 etap)

### Etap 1: Ozon kategoriyalarini yuklash
```http
POST /api/categories/ozon/sync/
```

### Etap 2: WB Excel fayllarini import qilish
```http
POST /api/products/import-excel/
Content-Type: multipart/form-data
file=@Полотна_для_сабельных_пил.xlsx
```

### Etap 3: Kategoriyalarni moslashtirish
```http
POST /api/categories/mappings/auto_match/
{"wb_category_name": "Полотна для сабельных пил"}

POST /api/categories/mappings/create_mapping/
{"wb_category_name": "Полотна для сабельных пил", "ozon_category_id": 17033926}
```

### Etap 4: Kategoriya atributlarini yuklash
```http
POST /api/categories/ozon/17033926/sync_attributes/
```

### Etap 5-6: Kartochka yaratish
```http
POST /api/products/{id}/assign_category/
{"ozon_category_id": 17033926}

POST /api/products/build_all_cards/
```

### Etap 7: Ozon'ga yuklash (1 → 25 → batches)
```http
POST /api/products/upload_to_ozon/
{}
# yoki tanlangan mahsulotlar uchun:
{"product_ids": [1, 2, 3]}
```

## Mahsulot statuslari

- `pending` — yangi import qilingan
- `mapped` — Ozon kategoriya biriktirilgan
- `ready` — kartochka yaratilgan, yuklashga tayyor
- `uploading` — yuklanmoqda
- `uploaded` — muvaffaqiyatli yuklangan
- `error` — xatolik yuz berdi

## Admin panel

`http://localhost:8000/admin/` — mahsulotlar, kategoriyalar, batch'larni boshqarish

## Loyiha tuzilmasi

```
wb_ozon_integration/
├── config/           # Django settings va URLs
├── products/         # WBProduct, UploadBatch modellari va viewlari
├── categories/       # WBCategory, OzonCategory, CategoryMapping modellari
├── integration/
│   ├── ozon_client.py     # Ozon API client
│   ├── category_service.py # Kategoriya sinxronizatsiya va moslashtirish
│   ├── product_service.py  # Kartochka yaratish va yuklash
│   └── wb_importer.py     # Excel import
└── db.sqlite3        # SQLite ma'lumotlar bazasi (102 ta mahsulot yuklangan)
```
