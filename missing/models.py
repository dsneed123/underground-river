"""
Missing persons models.
"""

from django.db import models
from django.urls import reverse


class MissingPersonStatus(models.TextChoices):
    """Status of missing person case."""
    MISSING = 'missing', 'Missing'
    FOUND = 'found', 'Found'
    DECEASED = 'deceased', 'Deceased'


class MissingPerson(models.Model):
    """
    Missing person entry.

    Entries require a source URL for verification.
    Only admins can add/verify entries.
    """

    name = models.CharField(
        max_length=200,
        help_text='Full name of missing person'
    )

    age = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Age at time of disappearance'
    )

    last_seen_date = models.DateField(
        null=True,
        blank=True,
        help_text='Date last seen'
    )

    last_seen_location = models.CharField(
        max_length=300,
        blank=True,
        help_text='Location where last seen'
    )

    description = models.TextField(
        blank=True,
        help_text='Physical description and circumstances'
    )

    photo = models.ImageField(
        upload_to='missing_persons/',
        null=True,
        blank=True,
        help_text='Photo of missing person'
    )

    source_url = models.URLField(
        help_text='Source URL for verification (required)'
    )

    source_name = models.CharField(
        max_length=200,
        blank=True,
        help_text='Name of source organization'
    )

    status = models.CharField(
        max_length=20,
        choices=MissingPersonStatus.choices,
        default=MissingPersonStatus.MISSING,
        db_index=True
    )

    is_verified = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Has this entry been verified by admin?'
    )

    contact_info = models.TextField(
        blank=True,
        help_text='Contact information for tips (e.g., hotline number)'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Missing Person'
        verbose_name_plural = 'Missing Persons'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'is_verified']),
            models.Index(fields=['last_seen_date']),
        ]

    def __str__(self):
        return f'{self.name} ({self.get_status_display()})'

    def get_absolute_url(self):
        return reverse('missing-detail', kwargs={'pk': self.pk})


class Tip(models.Model):
    """
    Anonymous tip about a missing person.

    Tips are stored but not displayed publicly.
    """

    missing_person = models.ForeignKey(
        MissingPerson,
        on_delete=models.CASCADE,
        related_name='tips'
    )

    content = models.TextField(
        max_length=2000,
        help_text='Tip content (max 2000 chars)'
    )

    location = models.CharField(
        max_length=300,
        blank=True,
        help_text='Location mentioned in tip'
    )

    is_reviewed = models.BooleanField(
        default=False,
        help_text='Has this tip been reviewed by admin?'
    )

    admin_notes = models.TextField(
        blank=True,
        help_text='Admin notes on this tip'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Tip'
        verbose_name_plural = 'Tips'
        ordering = ['-created_at']

    def __str__(self):
        return f'Tip for {self.missing_person.name} ({self.created_at.date()})'
