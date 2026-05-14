from django.db import models


class WBCategory(models.Model):
    name = models.CharField(max_length=500, verbose_name="Название категории WB")
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE,
                                related_name='children', verbose_name="Родительская категория")
    full_path = models.TextField(blank=True, verbose_name="Полный путь (breadcrumb)")

    class Meta:
        verbose_name = "Категория WB"
        verbose_name_plural = "Категории WB"

    def __str__(self):
        return self.full_path or self.name

    def save(self, *args, **kwargs):
        if self.parent:
            self.full_path = f"{self.parent.full_path} → {self.name}"
        else:
            self.full_path = self.name
        super().save(*args, **kwargs)


class OzonCategory(models.Model):
    ozon_id = models.BigIntegerField(unique=True, verbose_name="ID категории Ozon")
    name = models.CharField(max_length=500, verbose_name="Название категории Ozon")
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE,
                                related_name='children', verbose_name="Родительская категория")
    full_path = models.TextField(blank=True, verbose_name="Полный путь")

    class Meta:
        verbose_name = "Категория Ozon"
        verbose_name_plural = "Категории Ozon"

    def __str__(self):
        return f"[{self.ozon_id}] {self.name}"


class CategoryMapping(models.Model):
    wb_category = models.ForeignKey(WBCategory, on_delete=models.CASCADE,
                                     related_name='mappings', verbose_name="Категория WB")
    ozon_category = models.ForeignKey(OzonCategory, on_delete=models.CASCADE,
                                       related_name='mappings', verbose_name="Категория Ozon")
    confidence = models.FloatField(default=1.0, verbose_name="Степень уверенности (0-1)")
    is_manual = models.BooleanField(default=False, verbose_name="Задан вручную")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Сопоставление категорий"
        verbose_name_plural = "Сопоставление категорий"
        unique_together = ('wb_category', 'ozon_category')

    def __str__(self):
        return f"{self.wb_category} ↔ {self.ozon_category}"


class OzonCategoryAttribute(models.Model):
    TYPE_CHOICES = [
        ('string', 'Строка'),
        ('decimal', 'Число'),
        ('integer', 'Целое'),
        ('boolean', 'Булево'),
        ('multiselect', 'Множественный выбор'),
        ('option', 'Выбор из списка'),
        ('url', 'URL'),
    ]

    ozon_category = models.ForeignKey(OzonCategory, on_delete=models.CASCADE,
                                       related_name='attributes', verbose_name="Категория Ozon")
    attribute_id = models.BigIntegerField(verbose_name="ID атрибута Ozon")
    name = models.CharField(max_length=500, verbose_name="Название атрибута")
    description = models.TextField(blank=True, verbose_name="Описание")
    type = models.CharField(max_length=50, choices=TYPE_CHOICES, default='string')
    is_required = models.BooleanField(default=False, verbose_name="Обязательный")
    is_collection = models.BooleanField(default=False, verbose_name="Множественное значение")

    class Meta:
        verbose_name = "Атрибут категории Ozon"
        verbose_name_plural = "Атрибуты категорий Ozon"
        unique_together = ('ozon_category', 'attribute_id')

    def __str__(self):
        return f"{self.name} [{self.attribute_id}]"


class OzonAttributeValue(models.Model):
    attribute = models.ForeignKey(OzonCategoryAttribute, on_delete=models.CASCADE,
                                   related_name='values', verbose_name="Атрибут")
    value_id = models.BigIntegerField(verbose_name="ID значения")
    value = models.CharField(max_length=1000, verbose_name="Значение")

    class Meta:
        verbose_name = "Значение атрибута Ozon"
        verbose_name_plural = "Значения атрибутов Ozon"
        unique_together = ('attribute', 'value_id')

    def __str__(self):
        return self.value
