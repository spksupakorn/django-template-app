import pytest
from django.contrib.auth.models import Group

from apps.accounts.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(email="user@example.com", password="pass1234")


@pytest.fixture
def admin_user(db):
    u = User.objects.create_user(email="admin@example.com", password="pass1234")
    grp, _ = Group.objects.get_or_create(name="admin")
    u.groups.add(grp)
    return u
