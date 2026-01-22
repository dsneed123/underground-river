"""
URL patterns for missing persons template views.
"""

from django.urls import path
from django.views.generic import TemplateView
from .views import MissingPersonListView, MissingPersonDetailView

urlpatterns = [
    path('', MissingPersonListView.as_view(), name='missing-list'),
    path('submit/', TemplateView.as_view(template_name='missing/submit.html'), name='missing-submit'),
    path('<int:pk>/', MissingPersonDetailView.as_view(), name='missing-detail'),
]
