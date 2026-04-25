from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsRestaurateur
from .models import Restaurant
from .serializers import RestaurantSerializer, RestaurantListSerializer


class RestaurantViewSet(viewsets.ModelViewSet):
    """
    list/retrieve   → public (AllowAny)
    create          → IsRestaurateur
    update/destroy  → IsRestaurateur + owner uniquement
    """
    queryset = Restaurant.objects.filter(is_active=True).select_related('owner')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields   = ['name', 'cuisine_type', 'arrondissement']
    ordering_fields = ['name', 'arrondissement', 'delivery_fee']

    def get_serializer_class(self):
        if self.action == 'list':
            return RestaurantListSerializer
        return RestaurantSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        if self.action == 'create':
            return [IsRestaurateur()]
        # update, partial_update, destroy
        return [IsRestaurateur()]

    def get_queryset(self):
        qs = Restaurant.objects.select_related('owner')
        # Le restaurateur voit aussi ses restaurants inactifs
        if self.request.user.is_authenticated and self.request.user.is_restaurateur:
            if self.action in ('update', 'partial_update', 'destroy', 'my_restaurants'):
                return qs.filter(owner=self.request.user)
        return qs.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        # Vérifie que le restaurateur est bien le propriétaire
        restaurant = self.get_object()
        if restaurant.owner != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce restaurant.")
        serializer.save()

    @action(detail=False, methods=['get'], permission_classes=[IsRestaurateur])
    def my_restaurants(self, request):
        """GET /api/restaurants/my_restaurants/ — dashboard restaurateur."""
        qs = Restaurant.objects.filter(owner=request.user)
        serializer = RestaurantSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def by_arrondissement(self, request):
        """GET /api/restaurants/by_arrondissement/?arr=11"""
        arr = request.query_params.get('arr')
        if not arr:
            return Response({'error': 'Paramètre arr requis.'}, status=400)
        qs = self.get_queryset().filter(arrondissement=arr)
        serializer = RestaurantListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)
