"""
Rate limiting middleware using Redis backend.
IP addresses are hashed, not stored directly.
"""

import hashlib
import time
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse


class RateLimitMiddleware:
    """
    Rate limiting middleware that uses hashed IP addresses.
    Different limits for different endpoint types.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.default_limit = getattr(settings, 'RATE_LIMIT_DEFAULT', 60)
        self.submit_limit = getattr(settings, 'RATE_LIMIT_SUBMIT', 10)
        self.confirm_limit = getattr(settings, 'RATE_LIMIT_CONFIRM', 30)

    def __call__(self, request):
        if not self._should_rate_limit(request):
            return self.get_response(request)

        ip_hash = self._get_ip_hash(request)
        limit_type = self._get_limit_type(request)
        limit = self._get_limit(limit_type)

        cache_key = f'ratelimit:{limit_type}:{ip_hash}'

        if not self._check_rate_limit(cache_key, limit):
            return JsonResponse(
                {
                    'error': 'Rate limit exceeded',
                    'message': 'Too many requests. Please try again later.',
                    'retry_after': 60
                },
                status=429
            )

        response = self.get_response(request)
        return response

    def _should_rate_limit(self, request):
        """Only rate limit API endpoints and form submissions."""
        path = request.path
        if path.startswith('/api/'):
            return True
        if request.method == 'POST':
            return True
        return False

    def _get_ip_hash(self, request):
        """
        Get a hashed version of the client IP.
        We hash the IP to avoid storing identifiable information.
        """
        ip = self._get_client_ip(request)
        # Add a salt from settings for additional privacy
        salt = getattr(settings, 'SECRET_KEY', '')[:16]
        return hashlib.sha256(f'{salt}:{ip}'.encode()).hexdigest()[:32]

    def _get_client_ip(self, request):
        """Extract client IP, considering proxy headers."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '0.0.0.0')
        return ip

    def _get_limit_type(self, request):
        """Determine the type of rate limit based on the endpoint."""
        path = request.path

        # Submit actions (more restrictive)
        if '/api/sightings/' in path and request.method == 'POST':
            if '/confirm/' in path:
                return 'confirm'
            return 'submit'

        if '/api/missing/' in path and '/tip/' in path:
            return 'submit'

        return 'default'

    def _get_limit(self, limit_type):
        """Get the rate limit for a given type."""
        limits = {
            'default': self.default_limit,
            'submit': self.submit_limit,
            'confirm': self.confirm_limit,
        }
        return limits.get(limit_type, self.default_limit)

    def _check_rate_limit(self, cache_key, limit):
        """
        Check and update rate limit.
        Uses a sliding window approach.
        Returns True if request is allowed, False if rate limited.
        """
        current_time = int(time.time())
        window_start = current_time - 60  # 1-minute window

        # Get existing timestamps
        timestamps = cache.get(cache_key, [])

        # Filter to only timestamps within the window
        timestamps = [ts for ts in timestamps if ts > window_start]

        if len(timestamps) >= limit:
            return False

        # Add current timestamp and save
        timestamps.append(current_time)
        cache.set(cache_key, timestamps, timeout=120)  # 2-minute TTL

        return True
