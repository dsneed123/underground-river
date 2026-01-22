"""
Serializers for Missing Persons models.
"""

from rest_framework import serializers
from .models import MissingPerson, Tip, MissingPersonStatus


class MissingPersonListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing missing persons."""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta:
        model = MissingPerson
        fields = [
            'id',
            'name',
            'age',
            'last_seen_date',
            'last_seen_location',
            'status',
            'status_display',
            'is_verified',
            'photo',
            'created_at'
        ]


class MissingPersonDetailSerializer(serializers.ModelSerializer):
    """Full serializer for missing person detail view."""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    tip_count = serializers.SerializerMethodField()

    class Meta:
        model = MissingPerson
        fields = [
            'id',
            'name',
            'age',
            'last_seen_date',
            'last_seen_location',
            'description',
            'photo',
            'source_url',
            'source_name',
            'status',
            'status_display',
            'is_verified',
            'contact_info',
            'tip_count',
            'created_at',
            'updated_at'
        ]

    def get_tip_count(self, obj):
        return obj.tips.count()


class TipCreateSerializer(serializers.Serializer):
    """Serializer for submitting tips."""

    content = serializers.CharField(max_length=2000)
    location = serializers.CharField(max_length=300, required=False, allow_blank=True)

    # Bot detection
    honeypot = serializers.CharField(required=False, allow_blank=True, default='')
    pow_challenge = serializers.CharField(required=True)
    pow_nonce = serializers.CharField(required=True)
    form_loaded_at = serializers.FloatField(required=True)

    def validate_honeypot(self, value):
        if value:
            raise serializers.ValidationError('Invalid submission')
        return value

    def validate(self, data):
        from core.validators import validate_pow, validate_submission_timing

        validate_pow(data['pow_challenge'], data['pow_nonce'])
        validate_submission_timing(data['form_loaded_at'])

        return data

    def create(self, validated_data):
        missing_person = self.context.get('missing_person')
        return Tip.objects.create(
            missing_person=missing_person,
            content=validated_data['content'],
            location=validated_data.get('location', '')
        )


class MissingPersonSearchSerializer(serializers.Serializer):
    """Serializer for search parameters."""

    q = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(
        choices=MissingPersonStatus.choices,
        required=False
    )
    verified_only = serializers.BooleanField(required=False, default=False)


class MissingPersonSubmitSerializer(serializers.Serializer):
    """Serializer for public missing person submissions."""

    name = serializers.CharField(max_length=200)
    age = serializers.IntegerField(min_value=0, max_value=120, required=False, allow_null=True)
    last_seen_date = serializers.DateField(required=False, allow_null=True)
    last_seen_location = serializers.CharField(max_length=300, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    source_url = serializers.URLField(max_length=500)
    source_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    contact_info = serializers.CharField(required=False, allow_blank=True)

    # Bot detection
    honeypot = serializers.CharField(required=False, allow_blank=True, default='')
    pow_challenge = serializers.CharField(required=True)
    pow_nonce = serializers.CharField(required=True)
    form_loaded_at = serializers.FloatField(required=True)

    def validate_honeypot(self, value):
        if value:
            raise serializers.ValidationError('Invalid submission')
        return value

    def validate(self, data):
        from core.validators import validate_pow, validate_submission_timing

        validate_pow(data['pow_challenge'], data['pow_nonce'])
        validate_submission_timing(data['form_loaded_at'])

        return data

    def create(self, validated_data):
        # Remove bot detection fields
        validated_data.pop('honeypot', None)
        validated_data.pop('pow_challenge', None)
        validated_data.pop('pow_nonce', None)
        validated_data.pop('form_loaded_at', None)

        # Create unverified entry for admin review
        return MissingPerson.objects.create(
            is_verified=False,
            **validated_data
        )
