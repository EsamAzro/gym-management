from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("Phone number is required.")
        phone = str(phone).strip()
        email = extra_fields.get("email")
        if email:
            extra_fields["email"] = self.normalize_email(email).lower()
        role = str(extra_fields.get("role") or User.Role.MEMBER).strip().upper()
        extra_fields["role"] = role
        extra_fields.setdefault("is_active", True)

        user = self.model(phone=phone, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.full_clean()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(phone=phone, password=password, **extra_fields)


class User(TimeStampedModel, AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        RECEPTIONIST = "RECEPTIONIST", "Receptionist"
        TRAINER = "TRAINER", "Trainer"
        MEMBER = "MEMBER", "Member"

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, unique=True)
    email = models.EmailField(max_length=254, unique=True, null=True, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} ({self.phone})"


class MemberProfile(TimeStampedModel):
    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="member_profile",
    )
    code = models.CharField(max_length=50, unique=True, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "member_profiles"
        ordering = ["-created_at"]

    def clean(self):
        super().clean()
        if self.user_id and self.user.role != User.Role.MEMBER:
            raise ValidationError(
                {"user": "لا يمكن إنشاء ملف مشترك إلا للمستخدمين ذوي الدور MEMBER فقط."}
            )
        if self.birth_date and self.birth_date >= timezone.localdate():
            raise ValidationError(
                {"birth_date": "تاريخ الميلاد يجب أن يكون في الماضي."}
            )

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.code:
            self.code = f"GYM-{self.pk:04d}"
            MemberProfile.objects.filter(pk=self.pk).update(code=self.code)

    def __str__(self):
        return f"{self.code} - {self.user.full_name}"