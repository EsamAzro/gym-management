from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Q

from .models import MemberProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("id", "full_name", "phone", "email", "role", "is_active", "is_staff", "created_at")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("full_name", "phone", "email")
    readonly_fields = ("created_at", "updated_at", "last_login")
    ordering = ("-created_at",)
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Personal info", {"fields": ("full_name", "email", "role")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("phone", "full_name", "email", "role", "password1", "password2", "is_active", "is_staff"),
            },
        ),
    )


@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "user", "gender", "birth_date", "created_at")
    list_select_related = ("user",)
    list_filter = ("gender",)
    search_fields = ("code", "user__full_name", "user__phone", "user__email")
    readonly_fields = ("code", "created_at", "updated_at")
    ordering = ("-created_at",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            queryset = User.objects.filter(role=User.Role.MEMBER)
            object_id = request.resolver_match.kwargs.get("object_id") if request.resolver_match else None
            if object_id:
                profile = self.get_object(request, object_id)
                if profile and profile.user_id:
                    queryset = User.objects.filter(
                        Q(role=User.Role.MEMBER) | Q(pk=profile.user_id)
                    )
            kwargs["queryset"] = queryset
        return super().formfield_for_foreignkey(db_field, request, **kwargs)