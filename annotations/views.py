"""
ViewSets for the annotations app.

Provides CRUD-like endpoints for annotated images and their polygon
annotations. All views are scoped to the authenticated user's data.
"""

from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.parsers import FormParser, MultiPartParser

from .models import AnnotatedImage, Annotation
from .pagination import ImagePagination
from .serializers import (
    AnnotatedImageDetailSerializer,
    AnnotatedImageSerializer,
    AnnotationSerializer,
)


class AnnotatedImageViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    ViewSet for annotated images.

    Supports list, create, retrieve, and destroy actions.
    Update is intentionally excluded — images are immutable once uploaded;
    users should delete and re-upload instead.

    - list: returns the user's images with annotation counts
    - create: uploads a new image (multipart/form-data)
    - retrieve: returns a single image with all its annotations nested
    - destroy: deletes an image and its annotations (cascade)
    """

    pagination_class = ImagePagination
    parser_classes = (MultiPartParser, FormParser)

    def get_queryset(self):
        """
        Return images belonging to the authenticated user.

        For list actions, annotate with annotation count at the DB level
        for efficiency (avoids N+1 queries from SerializerMethodField).
        For retrieve, prefetch the related annotations.
        """
        queryset = AnnotatedImage.objects.filter(owner=self.request.user)

        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('annotations')
        else:
            queryset = queryset.annotate(db_annotations_count=Count('annotations'))

        return queryset

    def get_serializer_class(self):
        """Use the detail serializer (with nested annotations) for retrieve."""
        if self.action == 'retrieve':
            return AnnotatedImageDetailSerializer
        return AnnotatedImageSerializer

    def perform_create(self, serializer):
        """Owner is set automatically via the serializer's create() method."""
        serializer.save()


class AnnotationViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    ViewSet for polygon annotations on a specific image.

    Nested under images: accessed via /api/images/{image_id}/annotations/
    Deletion is accessed via /api/annotations/{pk}/ (flat route).

    All operations verify that the parent image belongs to the
    authenticated user.
    """

    serializer_class = AnnotationSerializer
    pagination_class = None

    def get_queryset(self):
        """
        Return annotations for a specific image owned by the current user.

        Filters by the image_id URL kwarg and ensures the parent image
        belongs to the authenticated user.
        """
        image_id = self.kwargs.get('image_id')

        if image_id is not None:
            return Annotation.objects.filter(
                image_id=image_id,
                image__owner=self.request.user,
            )

        # For the destroy action (flat route), scope to user's annotations
        return Annotation.objects.filter(image__owner=self.request.user)

    def perform_create(self, serializer):
        """
        Create an annotation on the specified image.

        Verifies that the image exists and belongs to the authenticated
        user before saving. Raises 404 if the image is not found or
        does not belong to the user.
        """
        image_id = self.kwargs['image_id']
        image = get_object_or_404(
            AnnotatedImage,
            pk=image_id,
            owner=self.request.user,
        )
        serializer.save(image=image)
