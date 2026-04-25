from django.db import models
from django.conf import settings


class Restaurant(models.Model):
    class CuisineType(models.TextChoices):
        SENEGALAISE  = 'senegalaise',  'Sénégalaise'
        CAMEROUNAISE = 'camerounaise', 'Camerounaise'
        IVOIRIENNE   = 'ivoirienne',   'Ivoirienne'
        MALIENNE     = 'malienne',     'Malienne'
        CONGOLAISE   = 'congolaise',   'Congolaise'
        ETHIOPIENNE  = 'ethiopienne',  'Éthiopienne'
        MAGHREBINE   = 'maghrebine',   'Maghrébine'
        PANAFRICAINE = 'panafricaine', 'Panafricaine'

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='restaurants',
        limit_choices_to={'role': 'restaurateur'},
    )
    name           = models.CharField(max_length=150)
    description    = models.TextField(blank=True)
    cuisine_type   = models.CharField(max_length=30, choices=CuisineType.choices)
    address        = models.CharField(max_length=255)
    arrondissement = models.PositiveSmallIntegerField(
        help_text='Arrondissement de Paris (1-20)',
    )
    phone        = models.CharField(max_length=20, blank=True)
    email        = models.EmailField(blank=True)
    logo         = models.ImageField(upload_to='restaurants/logos/', null=True, blank=True)
    banner       = models.ImageField(upload_to='restaurants/banners/', null=True, blank=True)
    opening_time = models.TimeField(default='10:00')
    closing_time = models.TimeField(default='22:00')
    delivery_fee  = models.DecimalField(max_digits=5, decimal_places=2, default=2.90)
    minimum_order = models.DecimalField(max_digits=6, decimal_places=2, default=15.00)
    is_active    = models.BooleanField(default=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Restaurant'
        verbose_name_plural = 'Restaurants'

    def __str__(self):
        return f'{self.name} ({self.get_cuisine_type_display()})'
