from rest_framework import serializers
from .models import Restaurant


class RestaurantSerializer(serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    cuisine_type_display = serializers.CharField(
        source='get_cuisine_type_display', read_only=True
    )

    class Meta:
        model = Restaurant
        fields = (
            'id', 'owner', 'owner_name', 'name', 'description',
            'cuisine_type', 'cuisine_type_display',
            'address', 'arrondissement',
            'phone', 'email', 'logo', 'banner',
            'opening_time', 'closing_time',
            'delivery_fee', 'minimum_order',
            'is_active', 'created_at',
        )
        read_only_fields = ('id', 'owner', 'created_at')

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.username


class RestaurantListSerializer(serializers.ModelSerializer):
    """Serializer allégé pour la liste (évite le surcharge réseau)."""
    cuisine_type_display = serializers.CharField(
        source='get_cuisine_type_display', read_only=True
    )

    class Meta:
        model = Restaurant
        fields = (
            'id', 'name', 'cuisine_type', 'cuisine_type_display',
            'arrondissement', 'logo', 'delivery_fee',
            'minimum_order', 'opening_time', 'closing_time',
        )
