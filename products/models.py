from django.db import models
from categories.models import OzonCategory


class WBProduct(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает обработки'),
        ('mapped', 'Категория сопоставлена'),
        ('ready', 'Готов к загрузке'),
        ('uploading', 'Загружается'),
        ('uploaded', 'Загружен'),
        ('error', 'Ошибка'),
    ]

    # Основная информация
    group = models.CharField(max_length=100, blank=True, verbose_name="Группа")
    seller_article = models.CharField(max_length=500, verbose_name="Артикул продавца")
    wb_article = models.CharField(max_length=100, blank=True, verbose_name="Артикул WB")
    name = models.CharField(max_length=1000, verbose_name="Наименование")
    seller_category = models.CharField(max_length=500, verbose_name="Категория продавца")
    brand = models.CharField(max_length=500, blank=True, verbose_name="Бренд")
    description = models.TextField(blank=True, verbose_name="Описание")
    photos = models.TextField(blank=True, verbose_name="Фото (URL через ;)")
    video = models.TextField(blank=True, verbose_name="Видео URL")
    color = models.CharField(max_length=500, blank=True, verbose_name="Цвет")
    barcode = models.CharField(max_length=100, blank=True, verbose_name="Баркод")

    # Габариты
    weight_without_packaging = models.FloatField(null=True, blank=True, verbose_name="Вес без упаковки (кг)")
    weight_with_packaging = models.FloatField(null=True, blank=True, verbose_name="Вес с упаковкой (кг)")
    height = models.FloatField(null=True, blank=True, verbose_name="Высота упаковки (см)")
    length = models.FloatField(null=True, blank=True, verbose_name="Длина упаковки (см)")
    width = models.FloatField(null=True, blank=True, verbose_name="Ширина упаковки (см)")

    # Дополнительные характеристики (JSON)
    extra_attributes = models.JSONField(default=dict, blank=True, verbose_name="Дополнительные атрибуты WB")

    # Ozon данные
    source_file = models.CharField(max_length=255, blank=True, verbose_name="Файл источника")
    ozon_category = models.ForeignKey(OzonCategory, null=True, blank=True, on_delete=models.SET_NULL,
                                       verbose_name="Категория Ozon")
    ozon_product_id = models.BigIntegerField(null=True, blank=True, verbose_name="ID товара в Ozon")
    ozon_task_id = models.BigIntegerField(null=True, blank=True, verbose_name="ID задачи загрузки Ozon")
    ozon_errors = models.JSONField(default=list, blank=True, verbose_name="Ошибки от Ozon")
    ozon_card = models.JSONField(default=dict, blank=True, verbose_name="Сформированная карточка Ozon")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Товар WB"
        verbose_name_plural = "Товары WB"
        ordering = ['seller_article']

    def __str__(self):
        return f"{self.seller_article} — {self.name}"

    def get_photo_list(self):
        if self.photos:
            return [p.strip() for p in self.photos.split(';') if p.strip()]
        return []


class UploadBatch(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает'),
        ('processing', 'В обработке'),
        ('done', 'Завершено'),
        ('error', 'Ошибка'),
    ]

    products = models.ManyToManyField(WBProduct, verbose_name="Товары")
    ozon_task_id = models.BigIntegerField(null=True, blank=True, verbose_name="ID задачи Ozon")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result = models.JSONField(default=dict, blank=True, verbose_name="Результат от Ozon")
    errors = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Пакет загрузки"
        verbose_name_plural = "Пакеты загрузки"

    def __str__(self):
        return f"Batch #{self.pk} ({self.status})"
