from rest_framework import serializers
from apps.menus.models import MenuItem
from .models import Order, OrderItem


class OrderItemInputSerializer(serializers.Serializer):
    """Reçu du frontend : {menu_item: id, quantity: n}"""
    menu_item = serializers.PrimaryKeyRelatedField(queryset=MenuItem.objects.all())
    quantity  = serializers.IntegerField(min_value=1, max_value=20)


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model  = OrderItem
        fields = ('id', 'menu_item', 'name', 'unit_price', 'quantity', 'subtotal')


class OrderSerializer(serializers.ModelSerializer):
    items            = OrderItemSerializer(many=True, read_only=True)
    status_display   = serializers.CharField(source='get_status_display', read_only=True)
    client_email     = serializers.EmailField(source='client.email', read_only=True)
    restaurant_name  = serializers.CharField(source='restaurant.name', read_only=True)

    class Meta:
        model  = Order
        fields = (
            'id', 'client', 'client_email',
            'restaurant', 'restaurant_name',
            'status', 'status_display',
            'delivery_address', 'note',
            'delivery_fee', 'total_items', 'total_price',
            'is_paid', 'stripe_session_id',
            'items', 'created_at', 'updated_at',
        )
        read_only_fields = (
            'id', 'client', 'restaurant', 'status',
            'delivery_fee', 'total_items', 'total_price',
            'is_paid', 'stripe_session_id',
            'created_at', 'updated_at',
        )


class OrderCreateSerializer(serializers.Serializer):
    """
    Payload de création :
    {
        "restaurant": 1,
        "delivery_address": "12 rue ...",
        "note": "Sans piment svp",
        "items": [
            {"menu_item": 3, "quantity": 2},
            {"menu_item": 5, "quantity": 1}
        ]
    }
    """
    restaurant       = serializers.IntegerField()
    delivery_address = serializers.CharField()
    note             = serializers.CharField(required=False, allow_blank=True, default='')
    items            = OrderItemInputSerializer(many=True, min_length=1)

    def validate(self, attrs):
        from apps.restaurants.models import Restaurant
        from django.utils import timezone

        # 1. Restaurant existe et est actif
        try:
            restaurant = Restaurant.objects.get(pk=attrs['restaurant'], is_active=True)
        except Restaurant.DoesNotExist:
            raise serializers.ValidationError({'restaurant': 'Restaurant introuvable ou inactif.'})

        # 2. Tous les items appartiennent au menu du jour de ce restaurant
        today = timezone.localdate()
        items_data = attrs['items']
        menu_item_ids = [i['menu_item'].id for i in items_data]
        valid_items = MenuItem.objects.filter(
            id__in=menu_item_ids,
            daily_menu__restaurant=restaurant,
            daily_menu__date=today,
            daily_menu__is_active=True,
            is_available=True,
        )
        if valid_items.count() != len(menu_item_ids):
            raise serializers.ValidationError({
                'items': 'Certains plats ne sont pas disponibles dans le menu du jour de ce restaurant.'
            })

        # 3. Calcul des totaux
        total_items = sum(
            item['menu_item'].price * item['quantity']
            for item in items_data
        )
        if total_items < restaurant.minimum_order:
            raise serializers.ValidationError({
                'items': f'Commande minimale : {restaurant.minimum_order}€ (actuel : {total_items}€).'
            })

        attrs['_restaurant']   = restaurant
        attrs['_total_items']  = total_items
        attrs['_total_price']  = total_items + restaurant.delivery_fee
        return attrs

    def create(self, validated_data):
        restaurant  = validated_data['_restaurant']
        client      = self.context['request'].user
        items_data  = validated_data['items']

        order = Order.objects.create(
            client           = client,
            restaurant       = restaurant,
            delivery_address = validated_data['delivery_address'],
            note             = validated_data.get('note', ''),
            delivery_fee     = restaurant.delivery_fee,
            total_items      = validated_data['_total_items'],
            total_price      = validated_data['_total_price'],
        )

        # Snapshot des prix au moment de la commande
        OrderItem.objects.bulk_create([
            OrderItem(
                order      = order,
                menu_item  = item['menu_item'],
                name       = item['menu_item'].name,
                unit_price = item['menu_item'].price,
                quantity   = item['quantity'],
            )
            for item in items_data
        ])

        return order


class OrderStatusUpdateSerializer(serializers.Serializer):
    """Utilisé par le restaurateur pour changer le statut."""
    status = serializers.ChoiceField(choices=Order.Status.choices)

    def validate_status(self, new_status):
        order = self.context['order']
        if not order.can_transition_to(new_status):
            raise serializers.ValidationError(
                f'Transition invalide : {order.status} → {new_status}.'
            )
        return new_status
