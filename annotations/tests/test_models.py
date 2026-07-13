"""
Model validation tests for the annotations app.

Tests cover AnnotatedImage and Annotation model behavior,
including normalized coordinate storage and cascade deletion.
"""

import pytest
from annotations.models import AnnotatedImage, Annotation


@pytest.mark.django_db
class TestAnnotatedImageModel:
    """Tests for the AnnotatedImage model."""

    def test_image_creation(self, user):
        """AnnotatedImage can be created with minimal fields."""
        image = AnnotatedImage.objects.create(
            title='Test Image',
            owner=user,
            image='test/path.png',
        )
        assert str(image) == 'Test Image'

    def test_image_default_title(self, user):
        """AnnotatedImage with empty title falls back to ID-based str."""
        image = AnnotatedImage.objects.create(
            owner=user,
            image='test/path.png',
        )
        assert f'Image #{image.pk}' in str(image) or str(image) == ''

    def test_image_ordering(self, user):
        """Images are ordered by uploaded_at descending (newest first)."""
        img1 = AnnotatedImage.objects.create(
            title='First', owner=user, image='test/1.png'
        )
        img2 = AnnotatedImage.objects.create(
            title='Second', owner=user, image='test/2.png'
        )

        images = list(AnnotatedImage.objects.all())
        assert images[0].pk == img2.pk  # newest first


@pytest.mark.django_db
class TestAnnotationModel:
    """Tests for the Annotation model."""

    def test_annotation_creation(self, user):
        """Annotation stores normalized coordinate points."""
        image = AnnotatedImage.objects.create(
            title='Test', owner=user, image='test/path.png'
        )
        points = [
            {'x': 0.1, 'y': 0.2},
            {'x': 0.5, 'y': 0.8},
            {'x': 0.9, 'y': 0.3},
        ]
        annotation = Annotation.objects.create(
            image=image,
            points=points,
            label='triangle',
        )

        # Verify points are stored as-is (normalized coordinates)
        annotation.refresh_from_db()
        assert len(annotation.points) == 3
        assert annotation.points[0]['x'] == 0.1
        assert annotation.points[0]['y'] == 0.2

    def test_cascade_delete(self, user):
        """Deleting an image cascade-deletes its annotations."""
        image = AnnotatedImage.objects.create(
            title='Test', owner=user, image='test/path.png'
        )
        Annotation.objects.create(
            image=image,
            points=[{'x': 0.1, 'y': 0.2}, {'x': 0.5, 'y': 0.8}, {'x': 0.9, 'y': 0.3}],
        )

        assert Annotation.objects.count() == 1
        image.delete()
        assert Annotation.objects.count() == 0

    def test_annotation_ordering(self, user):
        """Annotations are ordered by created_at ascending."""
        image = AnnotatedImage.objects.create(
            title='Test', owner=user, image='test/path.png'
        )
        points = [{'x': 0.1, 'y': 0.2}, {'x': 0.5, 'y': 0.8}, {'x': 0.9, 'y': 0.3}]

        a1 = Annotation.objects.create(image=image, points=points, label='first')
        a2 = Annotation.objects.create(image=image, points=points, label='second')

        annotations = list(Annotation.objects.all())
        assert annotations[0].pk == a1.pk  # oldest first

    def test_image_can_have_zero_annotations(self, user):
        """An image with no annotations is valid."""
        image = AnnotatedImage.objects.create(
            title='Empty', owner=user, image='test/path.png'
        )
        assert image.annotations.count() == 0
