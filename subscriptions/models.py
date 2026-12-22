from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from accounts.models import MemberProfile


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    duration_days = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    max_freezes = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
    )
    max_freeze_days = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Subscription(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        FROZEN = "FROZEN", "Frozen"
        EXPIRED = "EXPIRED", "Expired"
        CANCELLED = "CANCELLED", "Cancelled"

    member_profile = models.OneToOneField(
        MemberProfile,
        on_delete=models.CASCADE,
        related_name="subscription",
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(editable=False)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    freezes_used = models.PositiveIntegerField(default=0)
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
    )
    paid_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        editable=False,
    )
    remaining_balance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "subscriptions"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(freezes_used__gte=0),
                name="subscription_freezes_used_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(paid_amount__gte=0),
                name="subscription_paid_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(total_price__gte=0),
                name="subscription_total_price_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(remaining_balance__gte=0),
                name="subscription_remaining_balance_non_negative",
            ),
        ]

    def clean(self):
        super().clean()
        if self.plan_id:
            if self.total_price != self.plan.price:
                self.total_price = self.plan.price
            if self.paid_amount > self.total_price:
                raise ValidationError(
                    {"paid_amount": "المبلغ المدفوع لا يمكن أن يتجاوز سعر الاشتراك."}
                )
            if self.freezes_used > self.plan.max_freezes:
                raise ValidationError(
                    {"freezes_used": "عدد مرات التجميد لا يمكن أن يتجاوز الحد المسموح بالباقة."}
                )
            if self.end_date and self.end_date != self.start_date + timedelta(
                days=self.plan.duration_days
            ):
                if self.status != self.Status.FROZEN and self.freezes_used == 0:
                    raise ValidationError(
                        {"end_date": "تاريخ النهاية يجب أن يساوي تاريخ البداية مضافاً إليه مدة الباقة."}
                    )
            if self.remaining_balance is not None:
                expected_remaining = self.total_price - self.paid_amount
                if self.remaining_balance != expected_remaining:
                    raise ValidationError(
                        {"remaining_balance": "الرصيد المتبقي يجب أن يساوي السعر الكلي ناقص المبلغ المدفوع."}
                    )

        if self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "تاريخ النهاية يجب أن يكون بعد تاريخ البداية."}
            )

    def save(self, *args, **kwargs):
        self.total_price = self.plan.price
        self.remaining_balance = self.total_price - self.paid_amount
        if not self.end_date:
            self.end_date = self.start_date + timedelta(
                days=self.plan.duration_days
            )
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.member_profile.code} - {self.plan.name}"


class SubscriptionFreeze(models.Model):
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="freezes",
    )
    freeze_start = models.DateField()
    freeze_end = models.DateField()
    days_added = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "subscription_freezes"
        ordering = ["-freeze_start"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(days_added__gte=1),
                name="subscription_freeze_days_added_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(freeze_end__gte=models.F("freeze_start")),
                name="subscription_freeze_end_not_before_start",
            ),
        ]

    def clean(self):
        super().clean()
        if self.freeze_end < self.freeze_start:
            raise ValidationError(
                {"freeze_end": "تاريخ نهاية التجميد يجب أن لا يسبق تاريخ البداية."}
            )

        if self.subscription_id and self.days_added:
            expected_days = (self.freeze_end - self.freeze_start).days
            if self.days_added != expected_days:
                raise ValidationError(
                    {"days_added": "أيام التجميد يجب أن تساوي مدة فترة التجميد."}
                )

            if self.subscription.freezes_used + 1 > self.subscription.plan.max_freezes:
                raise ValidationError(
                    {"subscription": "تجاوزت الباقة الحد المسموح لمرات التجميد."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.subscription.member_profile.code} - {self.freeze_start}"


class Payment(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    payment_method = models.CharField(
        max_length=10,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
        editable=False,
    )
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments"
        ordering = ["-paid_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_amount_positive",
            ),
        ]

    def clean(self):
        super().clean()
        if self.subscription_id:
            if self.amount > self.subscription.remaining_balance:
                raise ValidationError(
                    {"amount": "قيمة الدفعة لا يمكن أن تتجاوز الرصيد المتبقي للاشتراك."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        is_new = self.pk is None
        super().save(*args, **kwargs)

        if is_new:
            self.subscription.paid_amount += self.amount
            self.subscription.remaining_balance = (
                self.subscription.total_price - self.subscription.paid_amount
            )
            self.subscription.save(update_fields=["paid_amount", "remaining_balance"])

    def __str__(self):
        return f"{self.subscription.member_profile.code} - {self.amount}"
