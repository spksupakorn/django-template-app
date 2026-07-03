from rest_framework.test import APIRequestFactory

from apps.accounts.permissions import HasPermission, IsInRole


def _req(user):
    r = APIRequestFactory().get("/")
    r.user = user
    return r


def test_is_in_role_allows_member(db, admin_user):
    perm = IsInRole("admin")()
    assert perm.has_permission(_req(admin_user), None) is True


def test_is_in_role_denies_non_member(db, user):
    perm = IsInRole("admin")()
    assert perm.has_permission(_req(user), None) is False


def test_has_permission_checks_perm(db, admin_user):
    # Grant the permission to the admin group at runtime for the test.
    from django.contrib.auth.models import Permission

    p = Permission.objects.get(codename="add_item", content_type__app_label="items")
    admin_user.groups.first().permissions.add(p)
    perm = HasPermission("items.add_item")()
    assert perm.has_permission(_req(admin_user), None) is True
