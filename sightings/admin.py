"""
Admin configuration for Sighting model.
"""

from django.contrib import admin
from .models import Sighting


@admin.register(Sighting)
class SightingAdmin(admin.ModelAdmin):
    """Admin for Sighting model."""

    list_display = [
        'id',
        'cell',
        'sighting_type',
        'confirmation_count',
        'is_expired',
        'expires_at',
        'created_at'
    ]
    list_filter = [
        'sighting_type',
        'is_expired',
        'created_at'
    ]
    search_fields = ['cell__h3_index', 'description']
    readonly_fields = ['cell', 'created_at', 'updated_at']
    ordering = ['-created_at']

    fieldsets = (
        (None, {
            'fields': ('cell', 'sighting_type', 'description')
        }),
        ('Status', {
            'fields': ('confirmation_count', 'is_expired', 'expires_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        # Sightings should be created through the API
        return False

    actions = ['mark_expired', 'mark_active']

    @admin.action(description='Mark selected sightings as expired')
    def mark_expired(self, request, queryset):
        count = queryset.update(is_expired=True)
        self.message_user(request, f'{count} sightings marked as expired')

    @admin.action(description='Mark selected sightings as active')
    def mark_active(self, request, queryset):
        count = queryset.update(is_expired=False)
        self.message_user(request, f'{count} sightings marked as active')
