from django.core.exceptions import ValidationError
from django.db import transaction

from .models import MemberProfile, User

USER_FIELDS = [
    "full_name",
    "phone",
    "email",
    "role",
    "is_active",
]

MEMBER_PROFILE_FIELDS = [
    "birth_date",
    "gender",
    "notes",
]


def _normalize_email(value):
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    return cleaned or None


def _normalize_enum(value):
    if value is None:
        return None
    cleaned = str(value).strip().upper()
    return cleaned or None


@transaction.atomic
def user_create(*, data):
    raw_role = data.get("role")
    role = _normalize_enum(raw_role) or User.Role.MEMBER
    is_active = data.get("is_active")
    if is_active is None:
        is_active = True

    password = data.get("password")
    user = User(
        full_name=str(data.get("full_name", "")).strip(),
        phone=str(data.get("phone", "")).strip(),
        email=_normalize_email(data.get("email")),
        role=role,
        is_active=is_active,
        is_staff=role == User.Role.ADMIN,
    )
    if password:
        user.set_password(password)
    else:
        user.set_unusable_password()

    user._skip_profile_signal = True
    user.full_clean()
    user.save()

    if user.role == User.Role.MEMBER:
        profile, _ = MemberProfile.objects.get_or_create(user=user)
        profile_updated = False
        for field in MEMBER_PROFILE_FIELDS:
            if field in data:
                value = data[field]
                if field == "gender":
                    value = _normalize_enum(value)
                setattr(profile, field, value)
                profile_updated = True
        if profile_updated:
            profile.full_clean()
            profile.save()

    return user


@transaction.atomic
def user_update(*, user, data):
    for field in USER_FIELDS:
        if field in data:
            value = data[field]
            if field == "email":
                value = _normalize_email(value)
            elif field == "role":
                value = _normalize_enum(value)
            elif isinstance(value, str):
                value = value.strip()
            setattr(user, field, value)

    if "password" in data and data["password"]:
        user.set_password(data["password"])

    user._skip_profile_signal = True
    user.full_clean()
    user.save()

    if user.role == User.Role.MEMBER:
        MemberProfile.objects.get_or_create(user=user)

    return user


@transaction.atomic
def user_set_active(*, user, is_active):
    if not isinstance(is_active, bool):
        raise ValidationError({"is_active": ["is_active must be a boolean value."]})
    user.is_active = is_active
    user.save(update_fields=["is_active", "updated_at"])
    return user


@transaction.atomic
def member_profile_update(*, profile, data):
    if profile.user.role != User.Role.MEMBER:
        raise ValidationError({"user": ["Only MEMBER users can have a profile."]})

    for field in MEMBER_PROFILE_FIELDS:
        if field in data:
            value = data[field]
            if field == "gender":
                value = _normalize_enum(value)
            setattr(profile, field, value)

    profile.full_clean()
    profile.save()
    return profile