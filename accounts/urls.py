"""
URL configuration for the accounts app.

All paths listed here are mounted under ``/api/auth/`` by the root URL
configuration (see config/urls.py).

Endpoints:
    POST /api/auth/login/     – Obtain JWT token pair (access + refresh).
    POST /api/auth/refresh/   – Refresh an expired access token.
    POST /api/auth/register/  – Create a new user account.
"""

from django.urls import path

from .views import CustomTokenObtainPairView, RegisterView, TokenRefreshView

app_name = "accounts"

urlpatterns = [
    path("login/", CustomTokenObtainPairView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("register/", RegisterView.as_view(), name="register"),
]
