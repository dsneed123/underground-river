"""
Forms for sighting submission with bot detection.
"""

from django import forms
from django.core.exceptions import ValidationError
from core.validators import validate_honeypot, validate_submission_timing, validate_pow
from .models import Sighting, SightingType


class SightingForm(forms.Form):
    """
    Form for submitting sightings with bot detection.
    Includes honeypot field, timing validation, and proof of work.
    """

    # Visible fields
    lat = forms.FloatField(
        min_value=-90,
        max_value=90,
        widget=forms.HiddenInput()
    )
    lng = forms.FloatField(
        min_value=-180,
        max_value=180,
        widget=forms.HiddenInput()
    )
    sighting_type = forms.ChoiceField(
        choices=SightingType.choices,
        initial=SightingType.ACTIVITY
    )
    description = forms.CharField(
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Optional: Add details about what you observed...'
        })
    )

    # Honeypot field - should remain empty
    # Named to look like a real field to bots
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'autocomplete': 'off',
            'tabindex': '-1',
            'class': 'sr-only'  # Screen reader only (hidden via CSS)
        })
    )

    # Timing validation
    form_loaded_at = forms.FloatField(widget=forms.HiddenInput())

    # Proof of work
    pow_challenge = forms.CharField(widget=forms.HiddenInput())
    pow_nonce = forms.CharField(widget=forms.HiddenInput())

    def clean_website(self):
        """Honeypot validation - should be empty."""
        value = self.cleaned_data.get('website', '')
        validate_honeypot(value)
        return value

    def clean(self):
        cleaned_data = super().clean()

        # Validate timing
        form_loaded_at = cleaned_data.get('form_loaded_at')
        if form_loaded_at:
            try:
                validate_submission_timing(form_loaded_at)
            except ValidationError as e:
                raise ValidationError(e.message)

        # Validate proof of work
        challenge = cleaned_data.get('pow_challenge')
        nonce = cleaned_data.get('pow_nonce')
        if challenge and nonce:
            try:
                validate_pow(challenge, nonce)
            except ValidationError as e:
                raise ValidationError(e.message)

        return cleaned_data

    def save(self):
        """Create sighting from form data."""
        return Sighting.create_from_location(
            lat=self.cleaned_data['lat'],
            lng=self.cleaned_data['lng'],
            sighting_type=self.cleaned_data['sighting_type'],
            description=self.cleaned_data.get('description', '')
        )
