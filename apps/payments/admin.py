from django.contrib import admin
from apps.orders.models import Order


class PaidOrder(Order):
    """Proxy model pour afficher les commandes payées dans l'app payments."""
    class Meta:
        proxy = True
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'


@admin.register(PaidOrder)
class PaidOrderAdmin(admin.ModelAdmin):
    list_display  = ('id', 'client', 'restaurant', 'total_price', 'stripe_session_id', 'created_at')
    list_filter   = ('is_paid',)
    search_fields = ('stripe_session_id', 'stripe_payment_intent', 'client__email')
    readonly_fields = ('stripe_session_id', 'stripe_payment_intent', 'is_paid')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_paid=True)

    def has_add_permission(self, request):
        return False
