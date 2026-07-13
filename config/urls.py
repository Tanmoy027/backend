"""
URL Configuration for 404 Project Not Found backend.

All API endpoints are prefixed with /api/ for clean separation
from any potential server-rendered pages.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),

    # API endpoints
    path('api/auth/', include('accounts.urls')),
    path('api/', include('tasks.urls')),
    path('api/', include('annotations.urls')),
]

# Serve media files in development
# In production, use a proper file server or cloud storage (S3, etc.)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
