from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model  = OrderItem
    extra  = 0
    fields = ('menu_item', 'name', 'unit_price', 'quantity')
    readonly_fields = ('menu_item', 'name', 'unit_price', 'quantity')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display   = ('id', 'client', 'restaurant', 'status', 'total_price', 'is_paid', 'created_at')
    list_filter    = ('status', 'is_paid', 'created_at')
    search_fields  = ('client__email', 'restaurant__name', 'stripe_session_id')
    readonly_fields = (
        'client', 'restaurant', 'total_items', 'total_price',
        'delivery_fee', 'stripe_session_id', 'stripe_payment_intent',
        'is_paid', 'created_at', 'updated_at',
    )
    list_editable  = ('status',)
    inlines        = [OrderItemInline]
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Commande', {'fields': ('client', 'restaurant', 'status')}),
        ('Livraison', {'fields': ('delivery_address', 'note', 'delivery_fee')}),
        ('Montants', {'fields': ('total_items', 'total_price')}),
        ('Paiement', {'fields': ('is_paid', 'stripe_session_id', 'stripe_payment_intent')}),
        ('Dates', {'fields': ('created_at', 'updated_at')}),
    )
