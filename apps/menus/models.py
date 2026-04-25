from django.db import models
from django.utils import timezone
from apps.restaurants.models import Restaurant


class DailyMenu(models.Model):
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name='daily_menus',
    )
    date      = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    note      = models.CharField(
        max_length=255, blank=True,
        help_text='Message du jour (ex: "Spécial fête de l\'indépendance")',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Un seul menu par restaurant par date
        unique_together = ('restaurant', 'date')
        ordering = ['-date']
        verbose_name = 'Menu du jour'
        verbose_name_plural = 'Menus du jour'

    def __str__(self):
        return f'{self.restaurant.name} — {self.date}'


class MenuItem(models.Model):
    class Category(models.TextChoices):
        ENTREE  = 'entree',  'Entrée'
        PLAT    = 'plat',    'Plat principal'
        DESSERT = 'dessert', 'Dessert'
        BOISSON = 'boisson', 'Boisson'
        EXTRA   = 'extra',   'Extra / Accompagnement'

    daily_menu  = models.ForeignKey(
        DailyMenu,
        on_delete=models.CASCADE,
        related_name='items',
    )
    name        = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category    = models.CharField(max_length=20, choices=Category.choices, default=Category.PLAT)
    price       = models.DecimalField(max_digits=6, decimal_places=2)
    image       = models.ImageField(upload_to='menus/items/', null=True, blank=True)
    is_available = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name = 'Plat'
        verbose_name_plural = 'Plats'

    def __str__(self):
        return f'{self.name} — {self.price}€ ({self.get_category_display()})'
