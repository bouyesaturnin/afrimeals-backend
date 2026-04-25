from django.contrib import admin
from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display  = ('name', 'owner', 'cuisine_type', 'arrondissement', 'is_active')
    list_filter   = ('cuisine_type', 'arrondissement', 'is_active')
    search_fields = ('name', 'owner__email')
    list_editable = ('is_active',)
    raw_id_fields = ('owner',)
