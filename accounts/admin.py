from django.contrib import admin

# Register your models here.
from .models import MemberProfile, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "phone", "email", "role", "is_active", "created_at")
    list_filter = ("role", "is_active")
    search_fields = ("full_name", "phone", "email")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)


@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "user", "gender", "birth_date", "created_at")
    list_filter = ("gender",)
    search_fields = ("code", "user__full_name", "user__phone")
    readonly_fields = ("code", "created_at", "updated_at")
    ordering = ("-created_at",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            kwargs["queryset"] = User.objects.filter(role=User.Role.MEMBER)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)