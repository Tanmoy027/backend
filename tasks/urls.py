"""
URL routing for the tasks app.

Uses DRF's ``DefaultRouter`` to auto-generate the standard RESTful URL
patterns (list, detail, etc.) for each ViewSet.

Registered routes::

    /api/tasks/              — TaskViewSet  (list, create)
    /api/tasks/{pk}/         — TaskViewSet  (retrieve, update, destroy)
    /api/tasks/bulk-reorder/ — TaskViewSet  (custom PATCH action)
    /api/tags/               — TagViewSet   (list, create)
"""

from rest_framework.routers import DefaultRouter

from .views import TagViewSet, TaskViewSet

router = DefaultRouter()
router.register('tasks', TaskViewSet, basename='task')
router.register('tags', TagViewSet, basename='tag')

urlpatterns = router.urls
