"""
WSGI config for underground_river project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'underground_river.settings')

application = get_wsgi_application()
