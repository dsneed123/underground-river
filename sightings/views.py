"""
Views for Sighting API.
"""

from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Sighting
from .serializers import (
    SightingSerializer,
    SightingListSerializer,
    SightingCreateSerializer,
    SightingConfirmSerializer
)


class SightingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for sightings.

    list: Get active sightings (optionally filtered by bounding box)
    create: Submit new sighting (with bot detection)
    confirm: Confirm an existing sighting
    """

    queryset = Sighting.objects.filter(is_expired=False)
    serializer_class = SightingSerializer

    def get_serializer_class(self):
        if self.action == 'list':
            return SightingListSerializer
        if self.action == 'create':
            return SightingCreateSerializer
        return SightingSerializer

    def get_queryset(self):
        """Filter queryset based on request parameters."""
        queryset = Sighting.objects.filter(is_expired=False)

        # Filter by bounding box if provided
        min_lat = self.request.query_params.get('min_lat')
        min_lng = self.request.query_params.get('min_lng')
        max_lat = self.request.query_params.get('max_lat')
        max_lng = self.request.query_params.get('max_lng')

        if all([min_lat, min_lng, max_lat, max_lng]):
            try:
                queryset = queryset.filter(
                    cell__center_lat__gte=float(min_lat),
                    cell__center_lat__lte=float(max_lat),
                    cell__center_lng__gte=float(min_lng),
                    cell__center_lng__lte=float(max_lng)
                )
            except ValueError:
                pass

        # Filter by sighting type
        sighting_type = self.request.query_params.get('type')
        if sighting_type:
            queryset = queryset.filter(sighting_type=sighting_type)

        return queryset.select_related('cell')

    def create(self, request, *args, **kwargs):
        """Create new sighting with bot detection."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sighting = serializer.save()

        # Return full sighting data
        output_serializer = SightingSerializer(sighting)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """
        Confirm an existing sighting.
        Increments confirmation count and slightly extends TTL.
        """
        sighting = self.get_object()

        # Validate honeypot
        serializer = SightingConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not sighting.is_active:
            return Response(
                {'error': 'This sighting has expired'},
                status=status.HTTP_400_BAD_REQUEST
            )

        sighting.confirm()

        return Response({
            'message': 'Sighting confirmed',
            'confirmation_count': sighting.confirmation_count,
            'expires_at': sighting.expires_at
        })

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get most recent sightings (last 6 hours)."""
        six_hours_ago = timezone.now() - timezone.timedelta(hours=6)
        queryset = self.get_queryset().filter(
            created_at__gte=six_hours_ago
        ).order_by('-created_at')[:50]

        serializer = SightingListSerializer(queryset, many=True)
        return Response({
            'count': len(serializer.data),
            'sightings': serializer.data
        })

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get sighting statistics."""
        queryset = Sighting.objects.filter(is_expired=False)

        # Count by type
        from django.db.models import Count
        type_counts = queryset.values('sighting_type').annotate(
            count=Count('id')
        )

        # Recent activity
        one_hour_ago = timezone.now() - timezone.timedelta(hours=1)
        recent_count = queryset.filter(created_at__gte=one_hour_ago).count()

        return Response({
            'total_active': queryset.count(),
            'recent_hour': recent_count,
            'by_type': {item['sighting_type']: item['count'] for item in type_counts}
        })
