"""
URL patterns for cells API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CellViewSet

router = DefaultRouter()
router.register(r'', CellViewSet, basename='cell')

urlpatterns = [
    path('', include(router.urls)),
]
