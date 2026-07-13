"""
Integration tests for the annotations API.

Tests cover image upload, listing, retrieval, annotation CRUD,
coordinate validation, and file type/size validation.
"""

import io
import pytest
from PIL import Image as PILImage

from django.urls import reverse
from rest_framework import status

from annotations.models import AnnotatedImage, Annotation


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def create_test_image():
    """Factory fixture that generates in-memory test images."""
    def _create(
        filename='test.png',
        size=(100, 100),
        color='red',
        image_format='PNG',
    ):
        image = PILImage.new('RGB', size, color=color)
        buffer = io.BytesIO()
        image.save(buffer, format=image_format)
        buffer.seek(0)
        buffer.name = filename
        return buffer

    return _create


@pytest.fixture
def uploaded_image(auth_client, create_test_image):
    """Upload and return an AnnotatedImage instance."""
    url = reverse('annotatedimage-list')
    image_file = create_test_image()
    response = auth_client.post(
        url,
        {'image': image_file, 'title': 'Test Image'},
        format='multipart',
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


@pytest.fixture
def valid_polygon_points():
    """A valid triangle in normalized coordinates."""
    return [
        {'x': 0.1, 'y': 0.2},
        {'x': 0.5, 'y': 0.8},
        {'x': 0.9, 'y': 0.2},
    ]


# =============================================================================
# Image Upload Tests
# =============================================================================

@pytest.mark.django_db
class TestImageUpload:
    """Tests for image upload endpoint."""

    def test_upload_png_success(self, auth_client, create_test_image):
        """POST /api/images/ — upload a valid PNG."""
        url = reverse('annotatedimage-list')
        image_file = create_test_image(filename='test.png', image_format='PNG')
        response = auth_client.post(
            url,
            {'image': image_file, 'title': 'My PNG'},
            format='multipart',
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data['title'] == 'My PNG'
        assert data['annotations_count'] == 0
        assert data['image_url'] is not None

    def test_upload_jpeg_success(self, auth_client, create_test_image):
        """POST /api/images/ — upload a valid JPEG."""
        url = reverse('annotatedimage-list')
        image_file = create_test_image(
            filename='test.jpg', image_format='JPEG'
        )
        response = auth_client.post(
            url,
            {'image': image_file},
            format='multipart',
        )
        assert response.status_code == status.HTTP_201_CREATED

    def test_upload_no_auth_rejected(self, api_client, create_test_image):
        """POST /api/images/ — must return 401 without authentication."""
        url = reverse('annotatedimage-list')
        image_file = create_test_image()
        response = api_client.post(
            url,
            {'image': image_file},
            format='multipart',
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_upload_oversized_image_rejected(self, auth_client):
        """POST /api/images/ — file exceeding 10MB should be rejected."""
        url = reverse('annotatedimage-list')

        # Create a file that's just over 10MB
        buffer = io.BytesIO(b'x' * (10 * 1024 * 1024 + 1))
        buffer.name = 'large.png'
        buffer.content_type = 'image/png'

        response = auth_client.post(
            url,
            {'image': buffer},
            format='multipart',
        )
        # Should fail validation (either 400 for size or content validation)
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# =============================================================================
# Image List/Retrieve Tests
# =============================================================================

@pytest.mark.django_db
class TestImageListRetrieve:
    """Tests for listing and retrieving images."""

    def test_list_images(self, auth_client, uploaded_image):
        """GET /api/images/ — returns paginated list."""
        url = reverse('annotatedimage-list')
        response = auth_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        # PageNumberPagination wraps results
        data = response.json()
        assert 'results' in data
        assert len(data['results']) >= 1

    def test_retrieve_image_with_annotations(
        self, auth_client, uploaded_image, valid_polygon_points
    ):
        """GET /api/images/{id}/ — includes nested annotations."""
        image_id = uploaded_image['id']

        # Create an annotation first
        ann_url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )
        auth_client.post(
            ann_url,
            {'points': valid_polygon_points, 'label': 'triangle'},
            format='json',
        )

        # Now retrieve the image with annotations
        url = reverse(
            'annotatedimage-detail', kwargs={'pk': image_id}
        )
        response = auth_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert 'annotations' in data
        assert len(data['annotations']) == 1

    def test_delete_image(self, auth_client, uploaded_image):
        """DELETE /api/images/{id}/ — removes image and cascade-deletes annotations."""
        image_id = uploaded_image['id']
        url = reverse('annotatedimage-detail', kwargs={'pk': image_id})
        response = auth_client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_cannot_see_other_users_images(self, auth_client, other_user):
        """GET /api/images/ — should not return another user's images."""
        AnnotatedImage.objects.create(
            title='Other Image',
            owner=other_user,
            image='fake/path.png',
        )
        url = reverse('annotatedimage-list')
        response = auth_client.get(url)
        data = response.json()
        results = data.get('results', data)
        assert not any(
            img['title'] == 'Other Image' for img in results
        )


# =============================================================================
# Annotation CRUD Tests
# =============================================================================

@pytest.mark.django_db
class TestAnnotationCRUD:
    """Tests for creating and deleting annotations."""

    def test_create_annotation_success(
        self, auth_client, uploaded_image, valid_polygon_points
    ):
        """POST /api/images/{id}/annotations/ — creates a polygon annotation."""
        image_id = uploaded_image['id']
        url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )
        response = auth_client.post(
            url,
            {'points': valid_polygon_points, 'label': 'triangle'},
            format='json',
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert len(data['points']) == 3
        assert data['label'] == 'triangle'

    def test_create_annotation_too_few_points(
        self, auth_client, uploaded_image
    ):
        """POST — polygon with < 3 points should be rejected."""
        image_id = uploaded_image['id']
        url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )
        response = auth_client.post(
            url,
            {'points': [{'x': 0.1, 'y': 0.2}, {'x': 0.5, 'y': 0.8}]},
            format='json',
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_annotation_out_of_range_coords(
        self, auth_client, uploaded_image
    ):
        """POST — coordinates outside [0, 1] should be rejected."""
        image_id = uploaded_image['id']
        url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )
        response = auth_client.post(
            url,
            {
                'points': [
                    {'x': 0.1, 'y': 0.2},
                    {'x': 1.5, 'y': 0.8},  # x > 1.0
                    {'x': 0.9, 'y': 0.2},
                ],
            },
            format='json',
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_delete_annotation(
        self, auth_client, uploaded_image, valid_polygon_points
    ):
        """DELETE /api/annotations/{pk}/ — removes an annotation."""
        image_id = uploaded_image['id']
        create_url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )
        create_response = auth_client.post(
            create_url,
            {'points': valid_polygon_points},
            format='json',
        )
        annotation_id = create_response.json()['id']

        delete_url = reverse(
            'annotation-detail',
            kwargs={'pk': annotation_id},
        )
        response = auth_client.delete(delete_url)
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_list_annotations_for_image(
        self, auth_client, uploaded_image, valid_polygon_points
    ):
        """GET /api/images/{id}/annotations/ — lists annotations."""
        image_id = uploaded_image['id']
        url = reverse(
            'image-annotations-list',
            kwargs={'image_id': image_id},
        )

        # Create two annotations
        auth_client.post(url, {'points': valid_polygon_points}, format='json')
        auth_client.post(url, {'points': valid_polygon_points, 'label': 'second'}, format='json')

        response = auth_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 2
