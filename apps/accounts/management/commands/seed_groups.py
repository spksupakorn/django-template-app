from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ROLES = {
    "admin": ["add", "change", "delete", "view"],
    "editor": ["add", "change", "view"],
    "viewer": ["view"],
}


class Command(BaseCommand):
    help = "Seed RBAC groups (admin/editor/viewer) with default permissions."

    def handle(self, *args, **options):
        for role, verbs in ROLES.items():
            group, _ = Group.objects.get_or_create(name=role)
            codenames = [f"{v}_item" for v in verbs]
            perms = Permission.objects.filter(codename__in=codenames)
            group.permissions.set(perms)
            self.stdout.write(self.style.SUCCESS(f"Seeded role '{role}' ({perms.count()} perms)"))
