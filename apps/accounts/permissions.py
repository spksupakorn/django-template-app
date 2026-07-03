from rest_framework.permissions import BasePermission


def IsInRole(*roles):
    role_set = set(roles)

    class _IsInRole(BasePermission):
        message = "You do not have the required role."

        def has_permission(self, request, view):
            user = request.user
            return bool(
                user
                and user.is_authenticated
                and user.groups.filter(name__in=role_set).exists()
            )

    _IsInRole.__name__ = "IsInRole_" + "_".join(roles)
    return _IsInRole


def HasPermission(perm):
    class _HasPermission(BasePermission):
        message = "You do not have the required permission."

        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.has_perm(perm))

    _HasPermission.__name__ = "HasPermission_" + perm.replace(".", "_")
    return _HasPermission
