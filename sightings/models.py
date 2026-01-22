"""
Sighting models for anonymous reports.
"""

from django.conf import settings
from django.contrib.gis.db import models
from django.utils import timezone
from datetime import timedelta


class SightingType(models.TextChoices):
    """Types of sightings that can be reported."""
    VEHICLE = 'vehicle', 'Vehicle'
    CHECKPOINT = 'checkpoint', 'Checkpoint'
    ACTIVITY = 'activity', 'Activity'
    OTHER = 'other', 'Other'


class Sighting(models.Model):
    """
    Anonymous sighting report.

    Privacy considerations:
    - No user identification stored
    - Exact location aggregated to H3 cell
    - Auto-expires after configurable TTL
    """

    cell = models.ForeignKey(
        'cells.Cell',
        on_delete=models.CASCADE,
        related_name='sightings',
        help_text='H3 cell containing this sighting'
    )

    sighting_type = models.CharField(
        max_length=20,
        choices=SightingType.choices,
        default=SightingType.ACTIVITY,
        db_index=True,
        help_text='Type of sighting'
    )

    description = models.TextField(
        max_length=500,
        blank=True,
        help_text='Optional description (max 500 chars)'
    )

    confirmation_count = models.PositiveIntegerField(
        default=1,
        help_text='Number of confirmations from other users'
    )

    is_expired = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Whether this sighting has expired'
    )

    expires_at = models.DateTimeField(
        db_index=True,
        help_text='When this sighting expires'
    )

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Sighting'
        verbose_name_plural = 'Sightings'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['cell', 'is_expired']),
            models.Index(fields=['sighting_type', 'is_expired']),
            models.Index(fields=['expires_at', 'is_expired']),
        ]

    def __str__(self):
        return f'{self.get_sighting_type_display()} at {self.cell.h3_index}'

    def save(self, *args, **kwargs):
        if not self.expires_at:
            ttl_hours = getattr(settings, 'SIGHTING_TTL_HOURS', 24)
            self.expires_at = timezone.now() + timedelta(hours=ttl_hours)
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        """Check if sighting is still active (not expired)."""
        return not self.is_expired and timezone.now() < self.expires_at

    @property
    def time_remaining(self):
        """Get time remaining until expiration."""
        if self.is_expired:
            return timedelta(0)
        remaining = self.expires_at - timezone.now()
        return max(remaining, timedelta(0))

    def mark_expired(self):
        """Mark this sighting as expired."""
        self.is_expired = True
        self.save(update_fields=['is_expired', 'updated_at'])

    def confirm(self):
        """Increment confirmation count."""
        self.confirmation_count += 1
        # Extend TTL slightly on confirmation (max 2x original)
        ttl_hours = getattr(settings, 'SIGHTING_TTL_HOURS', 24)
        max_expires = self.created_at + timedelta(hours=ttl_hours * 2)
        extension = timedelta(hours=1)
        new_expires = min(self.expires_at + extension, max_expires)
        self.expires_at = new_expires
        self.save(update_fields=['confirmation_count', 'expires_at', 'updated_at'])

    @classmethod
    def create_from_location(cls, lat, lng, sighting_type, description=''):
        """
        Create a new sighting from coordinates.
        Automatically assigns to appropriate H3 cell.
        """
        from cells.models import Cell
        from cells.utils import lat_lng_to_h3

        h3_index = lat_lng_to_h3(lat, lng)
        cell = Cell.get_or_create_from_h3(h3_index)

        return cls.objects.create(
            cell=cell,
            sighting_type=sighting_type,
            description=description
        )
