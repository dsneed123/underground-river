"""
Celery tasks for sighting management.
"""

import logging
from datetime import timedelta
from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def cleanup_expired():
    """
    Mark expired sightings as inactive.
    Runs every 5 minutes via Celery beat.
    """
    from .models import Sighting

    now = timezone.now()
    expired = Sighting.objects.filter(
        is_expired=False,
        expires_at__lte=now
    )

    count = expired.count()
    if count > 0:
        expired.update(is_expired=True)
        logger.info(f'Marked {count} sightings as expired')

    return {'expired_count': count}


@shared_task
def purge_old():
    """
    Permanently delete old expired sightings.
    Runs daily via Celery beat.
    """
    from .models import Sighting

    purge_days = getattr(settings, 'SIGHTING_PURGE_DAYS', 30)
    cutoff = timezone.now() - timedelta(days=purge_days)

    old_sightings = Sighting.objects.filter(
        is_expired=True,
        updated_at__lte=cutoff
    )

    count = old_sightings.count()
    if count > 0:
        old_sightings.delete()
        logger.info(f'Purged {count} old sightings')

    return {'purged_count': count}


@shared_task
def cleanup_empty_cells():
    """
    Remove cells that have no active sightings.
    Can be run periodically for cleanup.
    """
    from cells.models import Cell
    from django.db.models import Count

    empty_cells = Cell.objects.annotate(
        active_count=Count('sightings', filter=models.Q(sightings__is_expired=False))
    ).filter(active_count=0)

    count = empty_cells.count()
    if count > 0:
        empty_cells.delete()
        logger.info(f'Removed {count} empty cells')

    return {'removed_count': count}


# Import for model annotations
from django.db import models
