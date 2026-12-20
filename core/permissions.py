from rest_framework.permissions import BasePermission


class RoleRequiredPermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
            return False
        if getattr(user, "is_superuser", False):
            return True
        if getattr(user, "role", None) in self.allowed_roles:
            return True

        required_map = getattr(view, "required_permissions", {})
        required_perms = required_map.get(request.method, [])
        if not required_perms:
            return False
        return all(user.has_perm(perm) for perm in required_perms)


class ManagementRolePermission(RoleRequiredPermission):
    allowed_roles = ("ADMIN", "RECEPTIONIST")