"""
versenews/settings/test.py
──────────────────────────
Settings used when running the test suite locally (outside Docker).
Switch between SQLite (zero-setup) and PostgreSQL as needed.

Usage:
    python manage.py test --settings=versenews.settings.test
"""
from .development import *  # noqa: F401, F403

# ── Test database ─────────────────────────────────────────────────
# Option A: SQLite – no Postgres needed locally, fast, portable.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME':   BASE_DIR / 'test_db.sqlite3',  # noqa: F405
    }
}

# Option B: Use local Postgres (uncomment and fill in):
# DATABASES = {
#     'default': {
#         'ENGINE':   'django.db.backends.postgresql',
#         'NAME':     'versenews_test',
#         'USER':     'versenews_user',
#         'PASSWORD': 'testpassword',
#         'HOST':     'localhost',
#         'PORT':     '5432',
#     }
# }

# Faster password hashing in tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Silence migration output
class DisableMigrations:
    def __contains__(self, item):
        return True
    def __getitem__(self, item):
        return None

# Uncomment to skip all migrations (uses syncdb instead – faster):
# MIGRATION_MODULES = DisableMigrations()

# Email goes to console in tests
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# No need for media files in tests
DEFAULT_FILE_STORAGE = 'django.core.files.storage.InMemoryStorage'
