# versenews/settings.py
# ──────────────────────────────────────────────────────────────────
# LEGACY SHIM – kept for backwards-compatibility with any tool that
# imports 'versenews.settings' directly.
#
# All real settings now live in versenews/settings/
#   development.py  – local dev
#   production.py   – production / Docker
#   base.py         – shared base
#
# Set DJANGO_SETTINGS_MODULE to pick the right one:
#   export DJANGO_SETTINGS_MODULE=versenews.settings.production
# ──────────────────────────────────────────────────────────────────
import os

_env = os.environ.get('DJANGO_SETTINGS_MODULE', '')

if 'production' in _env:
    from versenews.settings.production import *   # noqa: F401, F403
else:
    from versenews.settings.development import *  # noqa: F401, F403
