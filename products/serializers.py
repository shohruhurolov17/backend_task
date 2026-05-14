from rest_framework import serializers
from .models import WBProduct, UploadBatch
from categories.models import OzonCategory


class OzonCategoryShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = OzonCategory
        fields = ['id', 'ozon_id', 'name', 'full_path']


class WBProductSerializer(serializers.ModelSerializer):
    ozon_category_detail = OzonCategoryShortSerializer(source='ozon_category', read_only=True)
    photo_list = serializers.SerializerMethodField()

    class Meta:
        model = WBProduct
        fields = '__all__'

    def get_photo_list(self, obj):
        return obj.get_photo_list()


class WBProductListSerializer(serializers.ModelSerializer):
    class Meta:
        model = WBProduct
        fields = ['id', 'seller_article', 'name', 'seller_category', 'brand', 'status',
                  'ozon_category', 'ozon_product_id', 'created_at']


class UploadBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadBatch
        fields = '__all__'
