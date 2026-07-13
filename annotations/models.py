"""
Models for the annotations app.

This module defines the database schema for image annotations:
- AnnotatedImage: stores user-uploaded images
- Annotation: stores polygon annotations drawn on those images

Design note on file validation:
    File type and size validation is intentionally handled at the serializer
    level rather than the model level. This ensures that invalid uploads
    produce clean DRF error responses (400 Bad Request with structured JSON)
    instead of raw Django ValidationErrors that bypass DRF's exception handling.
"""

from django.conf import settings
from django.db import models


class AnnotatedImage(models.Model):
    """
    Represents an image uploaded by a user for annotation.

    File validation (content type, file size) is performed at the serializer
    level to produce clean DRF-formatted error responses. This is a deliberate
    architectural choice — model-level validation raises Django ValidationErrors
    that DRF does not always catch gracefully in multipart form uploads.
    """

    image = models.ImageField(upload_to='annotated_images/%Y/%m/%d/')
    title = models.CharField(max_length=255, blank=True, default='')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='annotated_images',
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title or f'Image #{self.pk}'


class Annotation(models.Model):
    """
    A polygon annotation drawn on an AnnotatedImage.

    ──────────────────────────────────────────────────────────────────────
    CRITICAL DESIGN DECISION — Normalized Coordinates (0-1 range)
    ──────────────────────────────────────────────────────────────────────

    Coordinates are stored as **normalized values between 0.0 and 1.0**,
    NOT as raw pixel values. This is the single most important design
    decision in the annotation system and will break the feature if done
    incorrectly. Here's why:

    1. CROSS-DEVICE RENDERING
       The same image renders at vastly different sizes on different
       screens. A 4K monitor might render it at 1920px wide, while a
       mobile phone renders the same image at 400px wide.

    2. PIXEL COORDINATES ARE SCREEN-DEPENDENT
       If a user draws a polygon on a 1920px-wide rendering and we store
       raw pixel coords like {"x": 960, "y": 540}, those coordinates
       would point to a completely wrong location when the image is
       displayed at 800px on a tablet or 400px on mobile.

    3. FRONTEND → BACKEND (Save flow)
       When the user finishes drawing a polygon, the frontend converts
       pixel coordinates to normalized values by dividing by the current
       rendered image dimensions:
           normalized_x = pixel_x / rendered_width
           normalized_y = pixel_y / rendered_height

    4. BACKEND → FRONTEND (Display flow)
       When displaying saved annotations, the frontend converts
       normalized values back to pixel coordinates by multiplying by the
       current rendered image dimensions:
           pixel_x = normalized_x * rendered_width
           pixel_y = normalized_y * rendered_height

    5. STORAGE FORMAT
       Points are stored as a JSON list of {x, y} objects:
       [
           {"x": 0.25, "y": 0.10},
           {"x": 0.75, "y": 0.10},
           {"x": 0.75, "y": 0.90},
           {"x": 0.25, "y": 0.90}
       ]
       Each value is a float in the inclusive range [0.0, 1.0], where
       (0, 0) is the top-left corner and (1, 1) is the bottom-right.

    ──────────────────────────────────────────────────────────────────────
    """

    image = models.ForeignKey(
        AnnotatedImage,
        on_delete=models.CASCADE,
        related_name='annotations',
    )
    points = models.JSONField(
        help_text='List of {x, y} normalized coordinates (0-1 range)',
    )
    label = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.label or "Unlabeled"} on {self.image}'
