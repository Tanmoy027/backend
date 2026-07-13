"""
Serializers for the annotations app.

Handles validation, representation, and nested serialization for
AnnotatedImage and Annotation resources.
"""

from rest_framework import serializers

from .models import AnnotatedImage, Annotation


class AnnotationSerializer(serializers.ModelSerializer):
    """
    Serializer for polygon annotations.

    Validates that `points` is a list of at least 3 normalized {x, y}
    coordinate dicts, each with numeric values in the [0.0, 1.0] range.
    """

    class Meta:
        model = Annotation
        fields = ['id', 'image', 'points', 'label', 'created_at']
        read_only_fields = ['id', 'image', 'created_at']

    def validate_points(self, value):
        """
        Validate the polygon points array.

        Rules:
        - Must be a list
        - Must contain at least 3 points (minimum for a polygon)
        - Each point must be a dict with 'x' and 'y' keys
        - x and y must be numeric (int or float)
        - x and y must be in the [0.0, 1.0] range (normalized coords)
        """
        if not isinstance(value, list):
            raise serializers.ValidationError(
                'Points must be a list of coordinate objects.'
            )

        if len(value) < 3:
            raise serializers.ValidationError(
                'A polygon requires at least 3 points.'
            )

        for i, point in enumerate(value):
            if not isinstance(point, dict):
                raise serializers.ValidationError(
                    f'Point at index {i} must be an object with "x" and "y" keys.'
                )

            if 'x' not in point or 'y' not in point:
                raise serializers.ValidationError(
                    f'Point at index {i} is missing required "x" and/or "y" keys.'
                )

            x, y = point['x'], point['y']

            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                raise serializers.ValidationError(
                    f'Point at index {i}: "x" and "y" must be numeric values.'
                )

            if not (0.0 <= x <= 1.0) or not (0.0 <= y <= 1.0):
                raise serializers.ValidationError(
                    f'Point at index {i}: "x" and "y" must be in the '
                    f'[0.0, 1.0] range (normalized coordinates). '
                    f'Got x={x}, y={y}.'
                )

        return value


class AnnotatedImageSerializer(serializers.ModelSerializer):
    """
    Serializer for annotated images (list/create views).

    Provides image_url as an absolute URI and annotations_count
    as a computed field. File validation (type + size) is performed
    here rather than at the model level for clean DRF error responses.
    """

    image_url = serializers.SerializerMethodField()
    annotations_count = serializers.SerializerMethodField()

    class Meta:
        model = AnnotatedImage
        fields = [
            'id',
            'image',
            'title',
            'uploaded_at',
            'annotations_count',
            'image_url',
        ]
        read_only_fields = ['id', 'uploaded_at']

    def get_image_url(self, obj):
        """Return the absolute URL of the uploaded image."""
        request = self.context.get('request')
        if request and obj.image:
            return request.build_absolute_uri(obj.image.url)
        return None

    def get_annotations_count(self, obj):
        """Return the number of annotations on this image."""
        return obj.annotations.count()

    def validate_image(self, value):
        """
        Validate the uploaded image file.

        Checks:
        - Content type must be JPEG, PNG, or WebP
        - File size must not exceed 10 MB
        """
        allowed_types = ['image/jpeg', 'image/png', 'image/webp']
        if value.content_type not in allowed_types:
            raise serializers.ValidationError(
                f'Unsupported image type "{value.content_type}". '
                f'Allowed types: JPEG, PNG, WebP.'
            )

        max_size = 10 * 1024 * 1024  # 10 MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f'Image file too large ({value.size / (1024 * 1024):.1f} MB). '
                f'Maximum allowed size is 10 MB.'
            )

        return value

    def create(self, validated_data):
        """Set the owner to the currently authenticated user on creation."""
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class AnnotatedImageDetailSerializer(AnnotatedImageSerializer):
    """
    Extended serializer for the retrieve (detail) view.

    Inherits all fields from AnnotatedImageSerializer and adds a nested
    list of annotations so the client gets everything in a single request.
    """

    annotations = AnnotationSerializer(many=True, read_only=True)

    class Meta(AnnotatedImageSerializer.Meta):
        fields = AnnotatedImageSerializer.Meta.fields + ['annotations']
