"""
API URL configuration.
"""

from django.urls import path, include
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .validators import generate_pow_challenge


@api_view(['GET'])
def pow_challenge(request):
    """Generate a new proof of work challenge."""
    challenge = generate_pow_challenge()
    return Response(challenge)


@api_view(['GET'])
def health_check(request):
    """Health check endpoint for monitoring."""
    return Response({'status': 'healthy'})


urlpatterns = [
    path('health/', health_check, name='health-check'),
    path('pow/', pow_challenge, name='pow-challenge'),
    path('cells/', include('cells.urls')),
    path('sightings/', include('sightings.urls')),
    path('missing/', include('missing.api_urls')),
]
