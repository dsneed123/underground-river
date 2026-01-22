"""
Admin configuration for Missing Persons models.
"""

from django.contrib import admin
from .models import MissingPerson, Tip


@admin.register(MissingPerson)
class MissingPersonAdmin(admin.ModelAdmin):
    """Admin for MissingPerson model."""

    list_display = [
        'name',
        'age',
        'status',
        'is_verified',
        'last_seen_date',
        'last_seen_location',
        'tip_count',
        'created_at'
    ]
    list_filter = [
        'status',
        'is_verified',
        'last_seen_date',
        'created_at'
    ]
    search_fields = ['name', 'last_seen_location', 'description']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'age', 'photo', 'description')
        }),
        ('Last Known Information', {
            'fields': ('last_seen_date', 'last_seen_location')
        }),
        ('Source & Verification', {
            'fields': ('source_url', 'source_name', 'is_verified')
        }),
        ('Status & Contact', {
            'fields': ('status', 'contact_info')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def tip_count(self, obj):
        return obj.tips.count()
    tip_count.short_description = 'Tips'

    actions = ['verify_entries', 'unverify_entries', 'mark_as_found']

    @admin.action(description='Mark selected entries as verified')
    def verify_entries(self, request, queryset):
        count = queryset.update(is_verified=True)
        self.message_user(request, f'{count} entries verified')

    @admin.action(description='Mark selected entries as unverified')
    def unverify_entries(self, request, queryset):
        count = queryset.update(is_verified=False)
        self.message_user(request, f'{count} entries unverified')

    @admin.action(description='Mark selected as found')
    def mark_as_found(self, request, queryset):
        count = queryset.update(status='found')
        self.message_user(request, f'{count} entries marked as found')


@admin.register(Tip)
class TipAdmin(admin.ModelAdmin):
    """Admin for Tip model."""

    list_display = [
        'missing_person',
        'content_preview',
        'location',
        'is_reviewed',
        'created_at'
    ]
    list_filter = [
        'is_reviewed',
        'created_at'
    ]
    search_fields = ['content', 'location', 'missing_person__name']
    readonly_fields = ['missing_person', 'content', 'location', 'created_at']
    ordering = ['-created_at']

    fieldsets = (
        ('Tip Information', {
            'fields': ('missing_person', 'content', 'location')
        }),
        ('Review', {
            'fields': ('is_reviewed', 'admin_notes')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content'

    def has_add_permission(self, request):
        # Tips are submitted through the form
        return False

    def has_change_permission(self, request, obj=None):
        # Only allow reviewing/adding notes
        return True

    def has_delete_permission(self, request, obj=None):
        return True

    actions = ['mark_reviewed', 'mark_unreviewed']

    @admin.action(description='Mark selected tips as reviewed')
    def mark_reviewed(self, request, queryset):
        count = queryset.update(is_reviewed=True)
        self.message_user(request, f'{count} tips marked as reviewed')

    @admin.action(description='Mark selected tips as unreviewed')
    def mark_unreviewed(self, request, queryset):
        count = queryset.update(is_reviewed=False)
        self.message_user(request, f'{count} tips marked as unreviewed')
