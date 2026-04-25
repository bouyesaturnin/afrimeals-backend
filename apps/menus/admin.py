from django.contrib import admin
from .models import DailyMenu, MenuItem


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 1
    fields = ('name', 'category', 'price', 'is_available', 'image')


@admin.register(DailyMenu)
class DailyMenuAdmin(admin.ModelAdmin):
    list_display  = ('restaurant', 'date', 'is_active', 'items_count')
    list_filter   = ('is_active', 'date')
    search_fields = ('restaurant__name',)
    list_editable = ('is_active',)
    inlines       = [MenuItemInline]
    date_hierarchy = 'date'

    def items_count(self, obj):
        return obj.items.count()
    items_count.short_description = 'Nb plats'


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display  = ('name', 'daily_menu', 'category', 'price', 'is_available')
    list_filter   = ('category', 'is_available')
    search_fields = ('name', 'daily_menu__restaurant__name')
    list_editable = ('is_available', 'price')
