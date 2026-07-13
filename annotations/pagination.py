"""
Pagination classes for the annotations app.
"""

from rest_framework.pagination import PageNumberPagination


class ImagePagination(PageNumberPagination):
    """
    Pagination for annotated image listings.

    Defaults to 20 images per page. Clients can override via the
    `page_size` query parameter, up to a maximum of 100.
    """

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
