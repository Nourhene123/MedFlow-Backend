from django.contrib import admin
from .models import Clinique

@admin.register(Clinique)
class CliniqueAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant_id', 'email')
    filter_horizontal = ('managers',)