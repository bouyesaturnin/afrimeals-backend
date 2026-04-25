from rest_framework import generics, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework.mixins import RetrieveModelMixin, ListModelMixin

from apps.accounts.permissions import IsClient, IsRestaurateur
from .models import Order
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderStatusUpdateSerializer
)


class OrderViewSet(RetrieveModelMixin, ListModelMixin, GenericViewSet):
    """
    Commandes — accès selon le rôle :
    - Client      : voit uniquement ses propres commandes
    - Restaurateur : voit les commandes de ses restaurants
    """
    serializer_class = OrderSerializer

    def get_queryset(self):
        user = self.request.user
        qs   = Order.objects.select_related(
            'client', 'restaurant'
        ).prefetch_related('items__menu_item')

        if user.is_client:
            return qs.filter(client=user)

        if user.is_restaurateur:
            return qs.filter(restaurant__owner=user)

        return Order.objects.none()

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['patch'], permission_classes=[IsRestaurateur])
    def update_status(self, request, pk=None):
        """
        PATCH /api/orders/{id}/update_status/
        Body : {"status": "confirmed"}
        Réservé au restaurateur propriétaire du restaurant.
        """
        order = self.get_object()

        if order.restaurant.owner != request.user:
            raise PermissionDenied("Vous n'êtes pas le propriétaire de ce restaurant.")

        serializer = OrderStatusUpdateSerializer(
            data=request.data,
            context={'order': order},
        )
        serializer.is_valid(raise_exception=True)
        order.status = serializer.validated_data['status']
        order.save(update_fields=['status', 'updated_at'])

        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=['patch'], permission_classes=[IsClient])
    def cancel(self, request, pk=None):
        """
        PATCH /api/orders/{id}/cancel/
        Le client peut annuler uniquement si statut = pending.
        """
        order = self.get_object()

        if order.client != request.user:
            raise PermissionDenied("Cette commande ne vous appartient pas.")

        if not order.can_transition_to(Order.Status.CANCELLED):
            return Response(
                {'detail': f'Impossible d\'annuler une commande en statut « {order.get_status_display()} ».'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = Order.Status.CANCELLED
        order.save(update_fields=['status', 'updated_at'])
        return Response(OrderSerializer(order).data)


class OrderCreateView(generics.CreateAPIView):
    """
    POST /api/orders/create/
    Crée une commande (client uniquement).
    Le paiement Stripe est déclenché séparément.
    """
    serializer_class   = OrderCreateSerializer
    permission_classes = [IsClient]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(
            OrderSerializer(order, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )
