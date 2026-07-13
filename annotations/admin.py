"""
Admin configuration for the annotations app.
"""

from django.contrib import admin

from .models import AnnotatedImage, Annotation


@admin.register(AnnotatedImage)
class AnnotatedImageAdmin(admin.ModelAdmin):
    """Admin view for uploaded annotated images."""

    list_display = ['id', 'title', 'owner', 'uploaded_at']
    list_filter = ['uploaded_at']
    search_fields = ['title', 'owner__email']


@admin.register(Annotation)
class AnnotationAdmin(admin.ModelAdmin):
    """Admin view for polygon annotations."""

    list_display = ['id', 'image', 'label', 'created_at']
    list_filter = ['created_at']
    search_fields = ['label']
