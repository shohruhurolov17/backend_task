from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import WBCategory, OzonCategory, CategoryMapping, OzonCategoryAttribute
from .serializers import (
    WBCategorySerializer, OzonCategorySerializer, OzonCategoryTreeSerializer,
    CategoryMappingSerializer, OzonCategoryAttributeSerializer
)
from integration.category_service import CategoryService


class OzonCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = OzonCategory.objects.all()
    serializer_class = OzonCategorySerializer

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """Дерево категорий (только корневые + дочерние)"""
        roots = OzonCategory.objects.filter(parent=None)
        return Response(OzonCategoryTreeSerializer(roots, many=True).data)

    @action(detail=True, methods=['get'])
    def attributes(self, request, pk=None):
        """Атрибуты категории"""
        cat = self.get_object()
        attrs = OzonCategoryAttribute.objects.filter(ozon_category=cat)
        return Response(OzonCategoryAttributeSerializer(attrs, many=True).data)

    @action(detail=False, methods=['post'])
    def sync(self, request):
        """Этап 1: Загрузить/обновить дерево категорий Ozon из API"""
        service = CategoryService()
        try:
            result = service.sync_ozon_categories()
            return Response(result)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

    @action(detail=True, methods=['post'])
    def sync_attributes(self, request, pk=None):
        """Этап 4: Загрузить атрибуты категории из Ozon API"""
        cat = self.get_object()
        service = CategoryService()
        try:
            result = service.sync_category_attributes(cat.ozon_id)
            return Response(result)
        except Exception as e:
            return Response({'error': str(e)}, status=500)


class WBCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WBCategory.objects.all()
    serializer_class = WBCategorySerializer


class CategoryMappingViewSet(viewsets.ModelViewSet):
    queryset = CategoryMapping.objects.select_related('wb_category', 'ozon_category').all()
    serializer_class = CategoryMappingSerializer

    @action(detail=False, methods=['post'])
    def auto_match(self, request):
        """Этап 3: Автоматически сопоставить WB-категорию с Ozon"""
        wb_name = request.data.get('wb_category_name')
        if not wb_name:
            return Response({'error': 'wb_category_name required'}, status=400)
        service = CategoryService()
        candidates = service.match_categories(wb_name)
        return Response([
            {
                'ozon_category_id': c['ozon_category'].ozon_id,
                'ozon_category_name': c['ozon_category'].name,
                'ozon_full_path': c['ozon_category'].full_path,
                'score': round(c['score'], 3),
            }
            for c in candidates
        ])

    @action(detail=False, methods=['post'])
    def create_mapping(self, request):
        """Создать сопоставление WB-категории с Ozon-категорией"""
        wb_name = request.data.get('wb_category_name')
        ozon_id = request.data.get('ozon_category_id')
        if not wb_name or not ozon_id:
            return Response({'error': 'wb_category_name and ozon_category_id required'}, status=400)
        service = CategoryService()
        try:
            mapping = service.create_mapping(wb_name, int(ozon_id), is_manual=True)
            return Response(CategoryMappingSerializer(mapping).data)
        except Exception as e:
            return Response({'error': str(e)}, status=400)
