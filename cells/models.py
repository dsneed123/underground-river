"""
Cell models for H3 hexagonal grid.
"""

from django.contrib.gis.db import models
from django.contrib.gis.geos import Polygon


class Cell(models.Model):
    """
    Represents an H3 hexagonal cell on the map.
    Cells aggregate sightings for privacy and visualization.
    """

    h3_index = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text='H3 hexagon index at resolution 7'
    )

    geometry = models.PolygonField(
        srid=4326,
        help_text='Geographic boundary of the cell'
    )

    center_lat = models.FloatField(
        help_text='Latitude of cell center'
    )

    center_lng = models.FloatField(
        help_text='Longitude of cell center'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Cell'
        verbose_name_plural = 'Cells'
        indexes = [
            models.Index(fields=['h3_index']),
            models.Index(fields=['center_lat', 'center_lng']),
        ]

    def __str__(self):
        return f'Cell {self.h3_index}'

    @property
    def active_sighting_count(self):
        """Count of active (non-expired) sightings in this cell."""
        from sightings.models import Sighting
        return self.sightings.filter(is_expired=False).count()

    @property
    def total_confirmations(self):
        """Total confirmations for all active sightings in this cell."""
        from sightings.models import Sighting
        return sum(
            s.confirmation_count
            for s in self.sightings.filter(is_expired=False)
        )

    @classmethod
    def get_or_create_from_h3(cls, h3_index):
        """
        Get or create a cell from an H3 index.
        Automatically generates geometry from the H3 index.
        """
        from .utils import h3_to_geometry, h3_to_center

        try:
            return cls.objects.get(h3_index=h3_index)
        except cls.DoesNotExist:
            geometry = h3_to_geometry(h3_index)
            center = h3_to_center(h3_index)

            return cls.objects.create(
                h3_index=h3_index,
                geometry=geometry,
                center_lat=center[0],
                center_lng=center[1]
            )
