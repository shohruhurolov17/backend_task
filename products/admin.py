from django.contrib import admin
from .models import WBProduct, UploadBatch

@admin.register(WBProduct)
class WBProductAdmin(admin.ModelAdmin):
    list_display = ['seller_article', 'name', 'seller_category', 'brand', 'status', 'ozon_category']
    list_filter = ['status', 'seller_category']
    search_fields = ['seller_article', 'name', 'brand']
    readonly_fields = ['ozon_card', 'ozon_errors', 'extra_attributes', 'created_at', 'updated_at']

@admin.register(UploadBatch)
class UploadBatchAdmin(admin.ModelAdmin):
    list_display = ['pk', 'ozon_task_id', 'status', 'created_at']
