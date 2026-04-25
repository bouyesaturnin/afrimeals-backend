from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.permissions import IsRestaurateur
from .models import DailyMenu, MenuItem
from .serializers import (
    DailyMenuSerializer, DailyMenuListSerializer,
    MenuItemSerializer, MenuItemWriteSerializer,
)


class DailyMenuViewSet(viewsets.ModelViewSet):
    """
    list/retrieve   → public  (menus du jour actifs)
    create          → IsRestaurateur
    update/destroy  → IsRestaurateur + owner uniquement
    """
    filter_backends = []

    def get_queryset(self):
        today = timezone.localdate()
        qs = DailyMenu.objects.select_related('restaurant').prefetch_related('items')

        # Endpoint public : uniquement le menu du jour actif
        if self.action in ('list', 'retrieve', 'today'):
            return qs.filter(is_active=True, date=today)

        # Dashboard restaurateur : tous ses menus
        if self.request.user.is_authenticated and self.request.user.is_restaurateur:
            return qs.filter(restaurant__owner=self.request.user)

        return qs.filter(is_active=True, date=today)

    def get_serializer_class(self):
        if self.action == 'list':
            return DailyMenuListSerializer
        return DailyMenuSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'today'):
            return [permissions.AllowAny()]
        return [IsRestaurateur()]

    def perform_create(self, serializer):
        restaurant = serializer.validated_data.get('restaurant')
        # S'assure que le restaurateur possède bien ce restaurant
        if restaurant.owner != self.request.user:
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce restaurant.")
        # Vérifie qu'il n'existe pas déjà un menu pour cette date
        date = serializer.validated_data.get('date', timezone.localdate())
        if DailyMenu.objects.filter(restaurant=restaurant, date=date).exists():
            raise ValidationError({'date': 'Un menu existe déjà pour ce restaurant à cette date.'})
        serializer.save()

    def perform_update(self, serializer):
        menu = self.get_object()
        if menu.restaurant.owner != self.request.user:
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce menu.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.restaurant.owner != self.request.user:
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce menu.")
        instance.delete()

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def today(self, request):
        """GET /api/menus/today/ — tous les menus actifs du jour."""
        qs = self.get_queryset()
        # Filtre optionnel par arrondissement
        arr = request.query_params.get('arrondissement')
        if arr:
            qs = qs.filter(restaurant__arrondissement=arr)
        # Filtre optionnel par type de cuisine
        cuisine = request.query_params.get('cuisine_type')
        if cuisine:
            qs = qs.filter(restaurant__cuisine_type=cuisine)

        serializer = DailyMenuListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsRestaurateur])
    def my_menus(self, request):
        """GET /api/menus/my_menus/ — dashboard restaurateur."""
        qs = DailyMenu.objects.filter(
            restaurant__owner=request.user
        ).select_related('restaurant').prefetch_related('items').order_by('-date')
        serializer = DailyMenuSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


class MenuItemViewSet(viewsets.ModelViewSet):
    """
    Gestion des plats dans un DailyMenu.
    URL imbriquée : /api/menus/{daily_menu_pk}/items/
    """

    def get_queryset(self):
        return MenuItem.objects.filter(
            daily_menu_id=self.kwargs.get('daily_menu_pk')
        ).select_related('daily_menu__restaurant')

    def get_serializer_class(self):
        if self.request.method in ('POST', 'PUT', 'PATCH'):
            return MenuItemWriteSerializer
        return MenuItemSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [IsRestaurateur()]

    def _check_menu_ownership(self):
        menu = DailyMenu.objects.select_related('restaurant__owner').get(
            pk=self.kwargs.get('daily_menu_pk')
        )
        if menu.restaurant.owner != self.request.user:
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce menu.")
        return menu

    def perform_create(self, serializer):
        menu = self._check_menu_ownership()
        serializer.save(daily_menu=menu)

    def perform_update(self, serializer):
        self._check_menu_ownership()
        serializer.save()

    def perform_destroy(self, instance):
        self._check_menu_ownership()
        instance.delete()
