from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers as nested_routers
from .views import DailyMenuViewSet, MenuItemViewSet

# Router principal
router = DefaultRouter()
router.register(r'', DailyMenuViewSet, basename='daily-menu')

# Router imbriqué : /api/menus/{daily_menu_pk}/items/
items_router = nested_routers.NestedDefaultRouter(router, r'', lookup='daily_menu')
items_router.register(r'items', MenuItemViewSet, basename='menu-item')

urlpatterns = router.urls + items_router.urls
