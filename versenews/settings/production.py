"""
versenews/settings/production.py
──────────────────────────────────
Production settings.  Set DJANGO_SETTINGS_MODULE=versenews.settings.production

All sensitive values MUST come from environment variables.
No secrets, DEBUG=True, or open ALLOWED_HOSTS allowed here.
"""
from .base import *  # noqa: F401, F403
from decouple import config

DEBUG = False

# ── Hosts ─────────────────────────────────────────────────────────
# Example: ALLOWED_HOSTS=versenews.com,www.versenews.com
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='').split(',')

CSRF_TRUSTED_ORIGINS = [
    f'https://{h.strip()}' for h in ALLOWED_HOSTS if h.strip()
]

# ── Security middleware settings ──────────────────────────────────
SECURE_PROXY_SSL_HEADER        = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT            = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
SESSION_COOKIE_SECURE          = True
SESSION_COOKIE_HTTPONLY        = True
SESSION_COOKIE_SAMESITE        = 'Lax'
SESSION_COOKIE_AGE             = 60 * 60 * 24 * 14   # 2 weeks
CSRF_COOKIE_SECURE             = True
CSRF_COOKIE_HTTPONLY           = False   # JS needs to read it for AJAX
CSRF_COOKIE_SAMESITE           = 'Lax'
SECURE_HSTS_SECONDS            = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD            = True
SECURE_CONTENT_TYPE_NOSNIFF    = True
SECURE_BROWSER_XSS_FILTER      = True
X_FRAME_OPTIONS                = 'SAMEORIGIN'

# ── Database connection pooling ───────────────────────────────────
DATABASES['default']['CONN_MAX_AGE'] = 60  # noqa: F405

# ── Caches ────────────────────────────────────────────────────────
REDIS_URL = config('REDIS_URL', default='')

if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            },
            'KEY_PREFIX': 'versenews',
            'TIMEOUT': 300,
        }
    }
else:
    # Fallback: in-process memory cache (single-instance only)
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        }
    }

# ── Logging ───────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'filters': {
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
            'filters': ['require_debug_false'],
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'mail_admins'],
            'level': config('DJANGO_LOG_LEVEL', default='WARNING'),
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console', 'mail_admins'],
            'level': 'ERROR',
            'propagate': False,
        },
        'news': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ── Admin email (receives ERROR emails) ───────────────────────────
ADMINS = [
    (config('ADMIN_NAME', default='Admin'), config('ADMIN_EMAIL', default='')),
]
SERVER_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@versenews.com')

# ── Static files (WhiteNoise compressed + cached) ─────────────────
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
