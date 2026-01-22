"""
Admin configuration for Cell model.
"""

from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import Cell


@admin.register(Cell)
class CellAdmin(GISModelAdmin):
    """Admin for Cell model with map widget."""

    list_display = [
        'h3_index',
        'center_lat',
        'center_lng',
        'active_sighting_count',
        'created_at'
    ]
    list_filter = ['created_at']
    search_fields = ['h3_index']
    readonly_fields = ['h3_index', 'geometry', 'center_lat', 'center_lng', 'created_at', 'updated_at']

    def has_add_permission(self, request):
        # Cells are created automatically
        return False

    def has_change_permission(self, request, obj=None):
        return False
