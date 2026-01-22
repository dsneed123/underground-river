"""
URL patterns for sightings API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SightingViewSet

router = DefaultRouter()
router.register(r'', SightingViewSet, basename='sighting')

urlpatterns = [
    path('', include(router.urls)),
]
