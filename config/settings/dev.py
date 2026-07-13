"""
Development settings for 404 Project Not Found backend.

Extends base.py with development-friendly defaults:
- DEBUG enabled, SQLite database, permissive CORS, browsable API.
"""

from .base import *  # noqa: F401, F403

# =============================================================================
# Core
# =============================================================================

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# =============================================================================
# Database — SQLite for simplicity in dev
# =============================================================================
# Models are written to be Postgres-compatible (no SQLite-specific features).
# To swap to Postgres, just set DATABASE_URL in .env:
#   DATABASE_URL=postgres://user:password@localhost:5432/project_db

DATABASES = {
    'default': env.db('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}')  # noqa: F405
}

# =============================================================================
# CORS — Allow the Next.js dev server
# =============================================================================

CORS_ALLOWED_ORIGINS = env.list(  # noqa: F405
    'CORS_ALLOWED_ORIGINS',
    default=['http://localhost:3000', 'http://127.0.0.1:3000']
)

CSRF_TRUSTED_ORIGINS = env.list(  # noqa: F405
    'CSRF_TRUSTED_ORIGINS',
    default=['http://localhost:3000', 'http://127.0.0.1:3000']
)

# =============================================================================
# DRF — Enable browsable API in dev for easy debugging
# =============================================================================

REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (  # noqa: F405
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
)

# =============================================================================
# Email — Console backend for dev (prints emails to terminal)
# =============================================================================

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
