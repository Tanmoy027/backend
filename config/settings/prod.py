"""
Production settings for 404 Project Not Found backend.

Extends base.py with security hardening:
- DEBUG off, HTTPS enforcement, no browsable API, strict CORS.
"""

from .base import *  # noqa: F401, F403

# =============================================================================
# Core
# =============================================================================

DEBUG = False
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')  # noqa: F405

# =============================================================================
# Database — Postgres recommended for production
# =============================================================================

DATABASES = {
    'default': env.db('DATABASE_URL')  # noqa: F405
}

# =============================================================================
# Security — HTTPS enforcement
# =============================================================================

SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)  # noqa: F405
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# =============================================================================
# CORS — Strict, from environment
# =============================================================================

CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS')  # noqa: F405
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS')  # noqa: F405

# =============================================================================
# DRF — JSON only, no browsable API in production
# =============================================================================
# Per task constraints: "Don't add DRF's browsable API auth prompts to
# production settings."

REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (  # noqa: F405
    'rest_framework.renderers.JSONRenderer',
)

# =============================================================================
# Logging
# =============================================================================

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}
