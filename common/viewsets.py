from rest_framework import viewsets


class BaseViewSet(viewsets.ModelViewSet):
    """Common base; apps override queryset/serializer_class/permission_classes."""
    pass
