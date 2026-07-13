"""
Global pytest fixtures for the 404 Project Not Found backend.

These fixtures are automatically available to all tests across all apps.
They provide authenticated API clients, test users, and common test data.
"""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


@pytest.fixture
def api_client():
    """Unauthenticated DRF API test client."""
    return APIClient()


@pytest.fixture
def user(db):
    """Create and return a test user with email-based auth."""
    from accounts.models import User
    return User.objects.create_user(
        email='testuser@example.com',
        password='testpass123',
        first_name='Test',
        last_name='User',
    )


@pytest.fixture
def other_user(db):
    """Create a second user for testing ownership/isolation."""
    from accounts.models import User
    return User.objects.create_user(
        email='other@example.com',
        password='otherpass123',
        first_name='Other',
        last_name='User',
    )


@pytest.fixture
def auth_client(api_client, user):
    """
    Authenticated API client using JWT.
    Uses force_authenticate for speed — no need to go through the full
    token flow in every test. Token-based auth is tested separately.
    """
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def user_token(user):
    """Generate a valid JWT access token for the test user."""
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token)


@pytest.fixture
def auth_header(user_token):
    """Authorization header dict for manual token-based requests."""
    return {'HTTP_AUTHORIZATION': f'Bearer {user_token}'}
