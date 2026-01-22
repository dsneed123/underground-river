"""
Serializers for Cell model.
"""

from rest_framework import serializers
from .models import Cell


class CellSerializer(serializers.ModelSerializer):
    """Serializer for Cell model."""

    active_sighting_count = serializers.ReadOnlyField()
    total_confirmations = serializers.ReadOnlyField()
    geometry_geojson = serializers.SerializerMethodField()

    class Meta:
        model = Cell
        fields = [
            'id',
            'h3_index',
            'center_lat',
            'center_lng',
            'geometry_geojson',
            'active_sighting_count',
            'total_confirmations',
            'created_at',
            'updated_at'
        ]
        read_only_fields = fields

    def get_geometry_geojson(self, obj):
        """Return geometry as GeoJSON."""
        if obj.geometry:
            return {
                'type': 'Polygon',
                'coordinates': [list(obj.geometry.coords[0])]
            }
        return None


class CellSummarySerializer(serializers.Serializer):
    """Lightweight serializer for cell summaries (map display)."""

    h3_index = serializers.CharField()
    center_lat = serializers.FloatField()
    center_lng = serializers.FloatField()
    sighting_count = serializers.IntegerField()
    confirmation_count = serializers.IntegerField()
    latest_sighting = serializers.DateTimeField(allow_null=True)
    sighting_types = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )


class BoundingBoxSerializer(serializers.Serializer):
    """Serializer for bounding box queries."""

    min_lat = serializers.FloatField(min_value=-90, max_value=90)
    min_lng = serializers.FloatField(min_value=-180, max_value=180)
    max_lat = serializers.FloatField(min_value=-90, max_value=90)
    max_lng = serializers.FloatField(min_value=-180, max_value=180)

    def validate(self, data):
        if data['min_lat'] >= data['max_lat']:
            raise serializers.ValidationError(
                'min_lat must be less than max_lat'
            )
        if data['min_lng'] >= data['max_lng']:
            raise serializers.ValidationError(
                'min_lng must be less than max_lng'
            )
        return data
