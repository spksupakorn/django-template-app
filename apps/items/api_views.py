from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import Item
from .serializers import ItemSerializer


class ItemViewSet(viewsets.ViewSet):
    """Thin CRUD viewset delegating to services (demonstrates the layering)."""

    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request):
        page = self.paginate_queryset(Item.objects.all().order_by("-created_at"))
        serializer = self.serializer_class(page, many=True)
        return self.get_paginated_response(serializer.data)

    def retrieve(self, request, pk=None):
        item = services.get_item(pk)
        return Response(self.serializer_class(item).data)

    def create(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_item(**serializer.validated_data)
        return Response(self.serializer_class(item).data, status=status.HTTP_201_CREATED)

    def update(self, request, pk=None):
        serializer = self.serializer_class(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = services.update_item(pk, **serializer.validated_data)
        return Response(self.serializer_class(item).data)

    def partial_update(self, request, pk=None):
        return self.update(request, pk)

    def destroy(self, request, pk=None):
        services.delete_item(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # pagination helpers (use DefaultPagination configured globally)
    @property
    def paginator(self):
        from common.pagination import DefaultPagination

        if not hasattr(self, "_paginator"):
            self._paginator = DefaultPagination()
        return self._paginator

    def paginate_queryset(self, queryset):
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        return self.paginator.get_paginated_response(data)
