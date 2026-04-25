from django.db import models
from django.conf import settings
from apps.restaurants.models import Restaurant
from apps.menus.models import MenuItem


class Order(models.Model):

    class Status(models.TextChoices):
        PENDING   = 'pending',   'En attente'
        CONFIRMED = 'confirmed', 'Confirmée'
        DELIVERED = 'delivered', 'Livrée'
        CANCELLED = 'cancelled', 'Annulée'

    # Transitions autorisées
    ALLOWED_TRANSITIONS = {
        Status.PENDING:   [Status.CONFIRMED, Status.CANCELLED],
        Status.CONFIRMED: [Status.DELIVERED, Status.CANCELLED],
        Status.DELIVERED: [],
        Status.CANCELLED: [],
    }

    client     = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='orders',
        limit_choices_to={'role': 'client'},
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.PROTECT,
        related_name='orders',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    delivery_address = models.TextField()
    delivery_fee     = models.DecimalField(max_digits=5, decimal_places=2)
    total_items      = models.DecimalField(max_digits=8, decimal_places=2)
    total_price      = models.DecimalField(max_digits=8, decimal_places=2)

    # Stripe
    stripe_session_id      = models.CharField(max_length=255, blank=True)
    stripe_payment_intent  = models.CharField(max_length=255, blank=True)
    is_paid                = models.BooleanField(default=False)

    note       = models.TextField(blank=True, help_text='Instructions de livraison')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'

    def __str__(self):
        return f'Commande #{self.pk} — {self.client.email} — {self.get_status_display()}'

    def can_transition_to(self, new_status):
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, [])


class OrderItem(models.Model):
    order      = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    menu_item  = models.ForeignKey(
        MenuItem,
        on_delete=models.PROTECT,
        related_name='order_items',
    )
    name       = models.CharField(max_length=150)   # snapshot
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)  # snapshot
    quantity   = models.PositiveSmallIntegerField(default=1)

    class Meta:
        verbose_name = 'Ligne de commande'
        verbose_name_plural = 'Lignes de commande'

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f'{self.quantity}x {self.name} ({self.unit_price}€)'
