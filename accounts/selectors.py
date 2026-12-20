import django_filters
from django.db.models import Q

from .models import MemberProfile, User


class UserFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method="filter_search")
    role = django_filters.CharFilter(field_name="role", lookup_expr="iexact")
    is_active = django_filters.BooleanFilter()
    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "created_at"),
            ("full_name", "full_name"),
            ("id", "id"),
        )
    )

    class Meta:
        model = User
        fields = []

    def filter_search(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(full_name__icontains=value)
                | Q(phone__icontains=value)
                | Q(email__icontains=value)
            )
        return queryset


class MemberProfileFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method="filter_search")
    gender = django_filters.CharFilter(field_name="gender", lookup_expr="iexact")
    is_active = django_filters.BooleanFilter(field_name="user__is_active")
    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "created_at"),
            ("code", "code"),
            ("birth_date", "birth_date"),
            ("id", "id"),
        )
    )

    class Meta:
        model = MemberProfile
        fields = []

    def filter_search(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(code__icontains=value)
                | Q(user__full_name__icontains=value)
                | Q(user__phone__icontains=value)
                | Q(user__email__icontains=value)
            )
        return queryset


def _users_queryset():
    return User.objects.order_by("-created_at", "-id")


def _member_profiles_queryset():
    return MemberProfile.objects.select_related("user").order_by("-created_at", "-id")


def user_list(*, filters=None):
    qs = _users_queryset()
    if filters:
        qs = UserFilter(data=filters, queryset=qs).qs
    return qs


def user_get(*, user_id):
    return _users_queryset().filter(pk=user_id).first()


def user_get_by_phone(*, phone):
    return _users_queryset().filter(phone=phone).first()


def member_profile_list(*, filters=None):
    qs = _member_profiles_queryset()
    if filters:
        qs = MemberProfileFilter(data=filters, queryset=qs).qs
    return qs


def member_profile_get(*, profile_id):
    return _member_profiles_queryset().filter(pk=profile_id).first()


def member_profile_get_by_user(*, user_id):
    return _member_profiles_queryset().filter(user_id=user_id).first()


def member_profile_get_by_code(*, code):
    return _member_profiles_queryset().filter(code=code).first()