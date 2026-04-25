from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = 'client', 'Client'
        RESTAURATEUR = 'restaurateur', 'Restaurateur'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
    )
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    @property
    def is_client(self):
        return self.role == self.Role.CLIENT

    @property
    def is_restaurateur(self):
        return self.role == self.Role.RESTAURATEUR

    def __str__(self):
        return f'{self.email} ({self.role})'
