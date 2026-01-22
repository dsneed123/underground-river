"""
Views for Missing Persons.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.generic import ListView, DetailView
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import MissingPerson, Tip
from .serializers import (
    MissingPersonListSerializer,
    MissingPersonDetailSerializer,
    TipCreateSerializer,
    MissingPersonSearchSerializer,
    MissingPersonSubmitSerializer
)


# API ViewSet
class MissingPersonViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API ViewSet for missing persons.
    Read-only - entries are created/verified by admins.
    """

    queryset = MissingPerson.objects.filter(is_verified=True)
    serializer_class = MissingPersonListSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return MissingPersonDetailSerializer
        return MissingPersonListSerializer

    def get_queryset(self):
        queryset = MissingPerson.objects.filter(is_verified=True)

        # Search by name
        search = self.request.query_params.get('q')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(last_seen_location__icontains=search) |
                Q(description__icontains=search)
            )

        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    @action(detail=True, methods=['post'])
    def tip(self, request, pk=None):
        """Submit an anonymous tip for a missing person."""
        missing_person = self.get_object()

        serializer = TipCreateSerializer(
            data=request.data,
            context={'missing_person': missing_person}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {'message': 'Thank you. Your tip has been submitted.'},
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get missing persons statistics."""
        verified = MissingPerson.objects.filter(is_verified=True)

        from django.db.models import Count
        status_counts = verified.values('status').annotate(count=Count('id'))

        return Response({
            'total_verified': verified.count(),
            'by_status': {item['status']: item['count'] for item in status_counts}
        })

    @action(detail=False, methods=['post'])
    def submit(self, request):
        """Submit a missing person report for review."""
        serializer = MissingPersonSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {'message': 'Thank you. Your submission will be reviewed.'},
            status=status.HTTP_201_CREATED
        )


# Template Views
class MissingPersonListView(ListView):
    """Template view for listing missing persons."""

    model = MissingPerson
    template_name = 'missing/list.html'
    context_object_name = 'missing_persons'
    paginate_by = 20

    def get_queryset(self):
        queryset = MissingPerson.objects.filter(is_verified=True)

        # Search
        search = self.request.GET.get('q')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(last_seen_location__icontains=search)
            )

        # Status filter
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['status_filter'] = self.request.GET.get('status', '')
        context['status_choices'] = MissingPerson._meta.get_field('status').choices
        return context


class MissingPersonDetailView(DetailView):
    """Template view for missing person detail."""

    model = MissingPerson
    template_name = 'missing/detail.html'
    context_object_name = 'person'

    def get_queryset(self):
        return MissingPerson.objects.filter(is_verified=True)
