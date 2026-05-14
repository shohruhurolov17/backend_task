from django.contrib import admin
from .models import WBCategory, OzonCategory, CategoryMapping, OzonCategoryAttribute

@admin.register(WBCategory)
class WBCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'full_path']

@admin.register(OzonCategory)
class OzonCategoryAdmin(admin.ModelAdmin):
    list_display = ['ozon_id', 'name', 'full_path', 'parent']
    search_fields = ['name', 'full_path']

@admin.register(CategoryMapping)
class CategoryMappingAdmin(admin.ModelAdmin):
    list_display = ['wb_category', 'ozon_category', 'confidence', 'is_manual']

@admin.register(OzonCategoryAttribute)
class OzonCategoryAttributeAdmin(admin.ModelAdmin):
    list_display = ['name', 'attribute_id', 'ozon_category', 'type', 'is_required']
