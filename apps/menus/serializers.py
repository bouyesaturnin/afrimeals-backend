from rest_framework import serializers
from .models import DailyMenu, MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(
        source='get_category_display', read_only=True
    )

    class Meta:
        model = MenuItem
        fields = (
            'id', 'daily_menu', 'name', 'description',
            'category', 'category_display',
            'price', 'image', 'is_available', 'created_at',
        )
        read_only_fields = ('id', 'created_at')

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError('Le prix doit être supérieur à 0.')
        return value


class MenuItemWriteSerializer(serializers.ModelSerializer):
    """Serializer pour la création/modification d'un plat par le restaurateur."""

    class Meta:
        model = MenuItem
        fields = ('name', 'description', 'category', 'price', 'image', 'is_available')

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError('Le prix doit être supérieur à 0.')
        return value


class DailyMenuSerializer(serializers.ModelSerializer):
    items            = MenuItemSerializer(many=True, read_only=True)
    restaurant_name  = serializers.CharField(source='restaurant.name', read_only=True)
    restaurant_logo  = serializers.ImageField(source='restaurant.logo', read_only=True)
    items_count      = serializers.IntegerField(source='items.count', read_only=True)

    class Meta:
        model = DailyMenu
        fields = (
            'id', 'restaurant', 'restaurant_name', 'restaurant_logo',
            'date', 'is_active', 'note',
            'items', 'items_count', 'created_at',
        )
        read_only_fields = ('id', 'created_at')


class DailyMenuListSerializer(serializers.ModelSerializer):
    """Version allégée pour la liste — sans les items détaillés."""
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)
    restaurant_logo = serializers.ImageField(source='restaurant.logo', read_only=True)
    cuisine_type    = serializers.CharField(source='restaurant.cuisine_type', read_only=True)
    arrondissement  = serializers.IntegerField(source='restaurant.arrondissement', read_only=True)
    items_count     = serializers.IntegerField(source='items.count', read_only=True)
    price_from      = serializers.SerializerMethodField()

    class Meta:
        model = DailyMenu
        fields = (
            'id', 'restaurant', 'restaurant_name', 'restaurant_logo',
            'cuisine_type', 'arrondissement',
            'date', 'note', 'items_count', 'price_from',
        )

    def get_price_from(self, obj):
        item = obj.items.filter(is_available=True).order_by('price').first()
        return float(item.price) if item else None
