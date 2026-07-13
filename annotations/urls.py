"""
URL configuration for the annotations app.

Routes:
    GET/POST   /api/images/                              — list & create images
    GET/DELETE  /api/images/{id}/                         — retrieve & destroy image
    GET/POST   /api/images/{image_id}/annotations/        — list & create annotations
    DELETE     /api/annotations/{pk}/                     — destroy annotation
"""

from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AnnotatedImageViewSet, AnnotationViewSet

router = DefaultRouter()
router.register(r'images', AnnotatedImageViewSet, basename='annotatedimage')

# Nested annotation routes under images, plus a flat destroy route
annotation_list_create = AnnotationViewSet.as_view({
    'get': 'list',
    'post': 'create',
})

annotation_destroy = AnnotationViewSet.as_view({
    'delete': 'destroy',
})

manual_patterns = [
    path(
        'images/<int:image_id>/annotations/',
        annotation_list_create,
        name='image-annotations-list',
    ),
    path(
        'annotations/<int:pk>/',
        annotation_destroy,
        name='annotation-detail',
    ),
]

urlpatterns = router.urls + manual_patterns
