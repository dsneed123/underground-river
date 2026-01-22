"""
Validators for bot detection and proof of work.
"""

import hashlib
import time
from django.core.exceptions import ValidationError


def validate_pow(challenge, nonce, difficulty=4):
    """
    Validate a proof of work solution.

    The client must find a nonce that, when combined with the challenge,
    produces a hash starting with `difficulty` zeros.

    Args:
        challenge: The challenge string issued by the server
        nonce: The solution found by the client
        difficulty: Number of leading zeros required (default 4)

    Returns:
        bool: True if valid, raises ValidationError if not
    """
    if not challenge or not nonce:
        raise ValidationError('Invalid proof of work: missing challenge or nonce')

    combined = f'{challenge}:{nonce}'
    result = hashlib.sha256(combined.encode()).hexdigest()

    if not result.startswith('0' * difficulty):
        raise ValidationError('Invalid proof of work: incorrect solution')

    return True


def validate_submission_timing(form_loaded_at, min_seconds=3):
    """
    Validate that enough time has passed since the form was loaded.
    Bots typically submit forms instantly.

    Args:
        form_loaded_at: Timestamp when form was loaded (Unix timestamp)
        min_seconds: Minimum seconds that must pass (default 3)

    Returns:
        bool: True if valid, raises ValidationError if too fast
    """
    if not form_loaded_at:
        raise ValidationError('Invalid submission: missing timestamp')

    try:
        loaded_time = float(form_loaded_at)
    except (TypeError, ValueError):
        raise ValidationError('Invalid submission: invalid timestamp format')

    elapsed = time.time() - loaded_time

    if elapsed < min_seconds:
        raise ValidationError(
            f'Submission too fast. Please wait at least {min_seconds} seconds.'
        )

    # Also reject if timestamp is in the future or too old (> 1 hour)
    if elapsed < 0 or elapsed > 3600:
        raise ValidationError('Invalid submission: timestamp out of range')

    return True


def validate_honeypot(honeypot_value):
    """
    Validate that honeypot field is empty.
    Honeypot fields are hidden from real users but filled by bots.

    Args:
        honeypot_value: Value of the honeypot field

    Returns:
        bool: True if valid (empty), raises ValidationError if filled
    """
    if honeypot_value:
        raise ValidationError('Invalid submission')

    return True


def generate_pow_challenge():
    """
    Generate a new proof of work challenge.

    Returns:
        dict: Contains challenge string and timestamp
    """
    timestamp = int(time.time())
    challenge = hashlib.sha256(f'pow:{timestamp}'.encode()).hexdigest()[:16]

    return {
        'challenge': challenge,
        'timestamp': timestamp,
        'difficulty': 4
    }
