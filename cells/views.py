"""
Views for Cell API.
"""

from django.db.models import Count, Max, Sum
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Cell
from .serializers import CellSerializer, CellSummarySerializer, BoundingBoxSerializer
from .utils import get_cells_in_bbox, cells_to_geojson_collection


class CellViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing cells.
    Cells are read-only - they're created automatically when sightings are submitted.
    """

    queryset = Cell.objects.all()
    serializer_class = CellSerializer

    @action(detail=False, methods=['get'])
    def bbox(self, request):
        """
        Get cells within a bounding box.

        Query params:
            min_lat, min_lng, max_lat, max_lng: Bounding box coordinates
        """
        serializer = BoundingBoxSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        h3_indices = get_cells_in_bbox(
            data['min_lat'],
            data['min_lng'],
            data['max_lat'],
            data['max_lng']
        )

        # Get cells with sighting data
        cells = Cell.objects.filter(
            h3_index__in=h3_indices
        ).annotate(
            sighting_count=Count(
                'sightings',
                filter=models.Q(sightings__is_expired=False)
            ),
            confirmation_count=Sum(
                'sightings__confirmation_count',
                filter=models.Q(sightings__is_expired=False)
            ),
            latest_sighting=Max(
                'sightings__created_at',
                filter=models.Q(sightings__is_expired=False)
            )
        ).filter(sighting_count__gt=0)

        # Build summary data
        summaries = []
        for cell in cells:
            sighting_types = list(
                cell.sightings.filter(is_expired=False)
                .values_list('sighting_type', flat=True)
                .distinct()
            )
            summaries.append({
                'h3_index': cell.h3_index,
                'center_lat': cell.center_lat,
                'center_lng': cell.center_lng,
                'sighting_count': cell.sighting_count,
                'confirmation_count': cell.confirmation_count or 0,
                'latest_sighting': cell.latest_sighting,
                'sighting_types': sighting_types
            })

        return Response({
            'count': len(summaries),
            'cells': summaries
        })

    @action(detail=False, methods=['get'])
    def geojson(self, request):
        """
        Get cells as GeoJSON FeatureCollection.

        Query params:
            min_lat, min_lng, max_lat, max_lng: Bounding box coordinates
        """
        serializer = BoundingBoxSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        h3_indices = get_cells_in_bbox(
            data['min_lat'],
            data['min_lng'],
            data['max_lat'],
            data['max_lng']
        )

        # Get cells with sighting data
        cells = Cell.objects.filter(
            h3_index__in=h3_indices
        ).annotate(
            sighting_count=Count(
                'sightings',
                filter=models.Q(sightings__is_expired=False)
            ),
            confirmation_count=Sum(
                'sightings__confirmation_count',
                filter=models.Q(sightings__is_expired=False)
            )
        ).filter(sighting_count__gt=0)

        cells_data = [
            {
                'h3_index': cell.h3_index,
                'sighting_count': cell.sighting_count,
                'confirmation_count': cell.confirmation_count or 0
            }
            for cell in cells
        ]

        geojson = cells_to_geojson_collection(cells_data)
        return Response(geojson)


# Import models for annotation queries
from django.db import models
