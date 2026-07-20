"""
versenews/settings/development.py
──────────────────────────────────
Local development overrides.  Never use in production.
"""
from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = ['*']

# Show emails in terminal
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Disable password hashing speed-up (faster tests)
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Django Debug Toolbar (install separately: pip install django-debug-toolbar)
# Uncomment if you have it installed:
# INSTALLED_APPS += ['debug_toolbar']
# MIDDLEWARE.insert(1, 'debug_toolbar.middleware.DebugToolbarMiddleware')
# INTERNAL_IPS = ['127.0.0.1']
