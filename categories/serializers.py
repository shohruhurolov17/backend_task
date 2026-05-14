from rest_framework import serializers
from .models import WBCategory, OzonCategory, CategoryMapping, OzonCategoryAttribute


class WBCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = WBCategory
        fields = '__all__'


class OzonCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OzonCategory
        fields = '__all__'


class OzonCategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = OzonCategory
        fields = ['id', 'ozon_id', 'name', 'full_path', 'children']

    def get_children(self, obj):
        return OzonCategoryTreeSerializer(
            obj.children.all(), many=True, context=self.context
        ).data


class CategoryMappingSerializer(serializers.ModelSerializer):
    wb_category_name = serializers.CharField(source='wb_category.name', read_only=True)
    ozon_category_name = serializers.CharField(source='ozon_category.name', read_only=True)
    ozon_category_path = serializers.CharField(source='ozon_category.full_path', read_only=True)

    class Meta:
        model = CategoryMapping
        fields = '__all__'


class OzonCategoryAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = OzonCategoryAttribute
        fields = '__all__'
