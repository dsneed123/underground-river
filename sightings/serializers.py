"""
Serializers for Sighting model.
"""

from rest_framework import serializers
from .models import Sighting, SightingType


class SightingSerializer(serializers.ModelSerializer):
    """Full serializer for Sighting model."""

    cell_h3_index = serializers.CharField(source='cell.h3_index', read_only=True)
    cell_center_lat = serializers.FloatField(source='cell.center_lat', read_only=True)
    cell_center_lng = serializers.FloatField(source='cell.center_lng', read_only=True)
    sighting_type_display = serializers.CharField(
        source='get_sighting_type_display',
        read_only=True
    )
    is_active = serializers.BooleanField(read_only=True)
    time_remaining_seconds = serializers.SerializerMethodField()

    class Meta:
        model = Sighting
        fields = [
            'id',
            'cell_h3_index',
            'cell_center_lat',
            'cell_center_lng',
            'sighting_type',
            'sighting_type_display',
            'description',
            'confirmation_count',
            'is_active',
            'is_expired',
            'expires_at',
            'time_remaining_seconds',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id', 'confirmation_count', 'is_expired', 'expires_at',
            'created_at', 'updated_at'
        ]

    def get_time_remaining_seconds(self, obj):
        """Get time remaining in seconds."""
        return int(obj.time_remaining.total_seconds())


class SightingListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing sightings."""

    cell_h3_index = serializers.CharField(source='cell.h3_index', read_only=True)
    center_lat = serializers.FloatField(source='cell.center_lat', read_only=True)
    center_lng = serializers.FloatField(source='cell.center_lng', read_only=True)

    class Meta:
        model = Sighting
        fields = [
            'id',
            'cell_h3_index',
            'center_lat',
            'center_lng',
            'sighting_type',
            'confirmation_count',
            'created_at',
            'expires_at'
        ]


class SightingCreateSerializer(serializers.Serializer):
    """Serializer for creating new sightings."""

    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)
    sighting_type = serializers.ChoiceField(choices=SightingType.choices)
    description = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
        default=''
    )

    # Bot detection fields
    honeypot = serializers.CharField(
        required=False,
        allow_blank=True,
        default=''
    )
    pow_challenge = serializers.CharField(required=True)
    pow_nonce = serializers.CharField(required=True)
    form_loaded_at = serializers.FloatField(required=True)

    def validate_honeypot(self, value):
        """Honeypot field should be empty."""
        if value:
            raise serializers.ValidationError('Invalid submission')
        return value

    def validate(self, data):
        """Validate bot detection fields."""
        from core.validators import validate_pow, validate_submission_timing

        # Validate proof of work
        validate_pow(data['pow_challenge'], data['pow_nonce'])

        # Validate timing
        validate_submission_timing(data['form_loaded_at'])

        return data

    def create(self, validated_data):
        """Create new sighting from validated data."""
        return Sighting.create_from_location(
            lat=validated_data['lat'],
            lng=validated_data['lng'],
            sighting_type=validated_data['sighting_type'],
            description=validated_data.get('description', '')
        )


class SightingConfirmSerializer(serializers.Serializer):
    """Serializer for confirming sightings."""

    # Simple rate limiting via honeypot
    honeypot = serializers.CharField(
        required=False,
        allow_blank=True,
        default=''
    )

    def validate_honeypot(self, value):
        if value:
            raise serializers.ValidationError('Invalid submission')
        return value
