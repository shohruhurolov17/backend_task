from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from products.views import WBProductViewSet, ImportExcelView, UploadBatchViewSet
from categories.views import OzonCategoryViewSet, WBCategoryViewSet, CategoryMappingViewSet

router = DefaultRouter()
router.register(r'products', WBProductViewSet, basename='product')
router.register(r'batches', UploadBatchViewSet, basename='batch')
router.register(r'categories/ozon', OzonCategoryViewSet, basename='ozon-category')
router.register(r'categories/wb', WBCategoryViewSet, basename='wb-category')
router.register(r'categories/mappings', CategoryMappingViewSet, basename='mapping')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/products/import-excel/', ImportExcelView.as_view(), name='import-excel'),
    path('api-auth/', include('rest_framework.urls')),
]
