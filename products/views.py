import os
import tempfile
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from .models import WBProduct, UploadBatch
from .serializers import WBProductSerializer, WBProductListSerializer, UploadBatchSerializer
from integration.wb_importer import import_excel
from integration.product_service import UploadService, ProductCardBuilder


class WBProductViewSet(viewsets.ModelViewSet):
    queryset = WBProduct.objects.all()

    def get_serializer_class(self):
        if self.action == 'list':
            return WBProductListSerializer
        return WBProductSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        category_filter = self.request.query_params.get('seller_category')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if category_filter:
            qs = qs.filter(seller_category=category_filter)
        return qs

    @action(detail=True, methods=['post'])
    def assign_category(self, request, pk=None):
        """Назначить Ozon-категорию товару"""
        product = self.get_object()
        ozon_category_id = request.data.get('ozon_category_id')
        if not ozon_category_id:
            return Response({'error': 'ozon_category_id required'}, status=400)
        from categories.models import OzonCategory
        try:
            cat = OzonCategory.objects.get(ozon_id=ozon_category_id)
        except OzonCategory.DoesNotExist:
            try:
                cat = OzonCategory.objects.get(pk=ozon_category_id)
            except OzonCategory.DoesNotExist:
                return Response({'error': 'Category not found'}, status=404)
        product.ozon_category = cat
        product.status = 'mapped'
        product.save()
        return Response(WBProductSerializer(product).data)

    @action(detail=True, methods=['post'])
    def build_card(self, request, pk=None):
        """Сформировать карточку Ozon для товара"""
        product = self.get_object()
        if not product.ozon_category:
            return Response({'error': 'Сначала назначьте категорию Ozon'}, status=400)
        try:
            builder = ProductCardBuilder()
            card = builder.build_card(product)
            product.ozon_card = card
            product.status = 'ready'
            product.save()
            return Response({'card': card, 'product_id': product.id})
        except Exception as e:
            return Response({'error': str(e)}, status=500)

    @action(detail=False, methods=['post'])
    def build_all_cards(self, request):
        """Сформировать карточки для всех товаров со статусом 'mapped'"""
        products = WBProduct.objects.filter(status='mapped')
        builder = ProductCardBuilder()
        results = {'success': 0, 'errors': []}
        for product in products:
            try:
                card = builder.build_card(product)
                product.ozon_card = card
                product.status = 'ready'
                product.save()
                results['success'] += 1
            except Exception as e:
                results['errors'].append({'id': product.id, 'error': str(e)})
        return Response(results)

    @action(detail=False, methods=['post'])
    def upload_to_ozon(self, request):
        """Загрузить товары в Ozon (по алгоритму 1→25→батчи)"""
        product_ids = request.data.get('product_ids')
        service = UploadService()
        result = service.upload_products(product_ids=product_ids)
        return Response(result)

    @action(detail=False, methods=['get'])
    def check_upload_status(self, request):
        """Проверить статус задачи загрузки"""
        task_id = request.query_params.get('task_id')
        if not task_id:
            return Response({'error': 'task_id required'}, status=400)
        service = UploadService()
        result = service.check_task_status(int(task_id))
        return Response(result)


class ImportExcelView(APIView):
    """POST /api/products/import-excel/ — загрузить Excel-файл с товарами WB"""

    def post(self, request):
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({'error': 'file required'}, status=400)

        suffix = os.path.splitext(file_obj.name)[1]
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            for chunk in file_obj.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        try:
            result = import_excel(tmp_path, source_name=file_obj.name)
        finally:
            os.unlink(tmp_path)

        return Response(result, status=status.HTTP_201_CREATED)


class UploadBatchViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UploadBatch.objects.all().order_by('-created_at')
    serializer_class = UploadBatchSerializer

    @action(detail=True, methods=['post'])
    def check_status(self, request, pk=None):
        batch = self.get_object()
        if not batch.ozon_task_id:
            return Response({'error': 'No task_id'}, status=400)
        service = UploadService()
        result = service.check_task_status(batch.ozon_task_id)
        batch.result = result
        batch.save()
        return Response(result)
