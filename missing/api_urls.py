"""
URL patterns for missing persons API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import MissingPersonViewSet

router = DefaultRouter()
router.register(r'', MissingPersonViewSet, basename='missing-person')

urlpatterns = [
    path('', include(router.urls)),
]
