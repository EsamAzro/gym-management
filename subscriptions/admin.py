from django.contrib import admin, messages

from .models import Payment, Subscription, SubscriptionFreeze, SubscriptionPlan
from .services import (
    subscription_activate,
    subscription_cancel,
    subscription_expire,
    subscription_renew,
    subscription_unfreeze,
)
@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "duration_days",
        "price",
        "max_freezes",
        "max_freeze_days",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("name",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "member_profile",
        "plan",
        "start_date",
        "end_date",
        "status",
        "freezes_used",
        "total_price",
        "paid_amount",
        "remaining_balance",
    )
    list_filter = ("status", "plan")
    search_fields = (
        "member_profile__code",
        "member_profile__user__full_name",
        "member_profile__user__phone",
    )
    readonly_fields = (
        "end_date",
        "freezes_used",
        "total_price",
        "paid_amount",
        "remaining_balance",
        "created_at",
        "updated_at",
    )
    actions = (
        "activate_subscriptions",
        "renew_subscriptions",
        "cancel_subscriptions",
        "expire_subscriptions",
        "unfreeze_subscriptions",
    )

    @admin.action(description="تفعيل الاشتراكات المحددة")
    def activate_subscriptions(self, request, queryset):
        for subscription in queryset:
            subscription_activate(subscription=subscription)
        self.message_user(request, "تم تفعيل الاشتراكات المحددة.", messages.SUCCESS)

    @admin.action(description="تجديد الاشتراكات المحددة")
    def renew_subscriptions(self, request, queryset):
        for subscription in queryset:
            subscription_renew(subscription=subscription)
        self.message_user(request, "تم تجديد الاشتراكات المحددة.", messages.SUCCESS)

    @admin.action(description="إلغاء الاشتراكات المحددة")
    def cancel_subscriptions(self, request, queryset):
        for subscription in queryset:
            subscription_cancel(subscription=subscription)
        self.message_user(request, "تم إلغاء الاشتراكات المحددة.", messages.SUCCESS)

    @admin.action(description="اعتبار الاشتراكات منتهية")
    def expire_subscriptions(self, request, queryset):
        for subscription in queryset:
            subscription_expire(subscription=subscription)
        self.message_user(request, "تم تحويل الاشتراكات المحددة إلى منتهية.", messages.SUCCESS)

    @admin.action(description="فك تجميد الاشتراكات المحددة")
    def unfreeze_subscriptions(self, request, queryset):
        for subscription in queryset:
            subscription_unfreeze(subscription=subscription)
        self.message_user(request, "تم فك تجميد الاشتراكات المحددة.", messages.SUCCESS)


@admin.register(SubscriptionFreeze)
class SubscriptionFreezeAdmin(admin.ModelAdmin):
    list_display = (
        "subscription",
        "freeze_start",
        "freeze_end",
        "days_added",
        "reason",
        "created_at",
    )
    list_filter = ("freeze_start", "freeze_end")
    search_fields = (
        "subscription__member_profile__code",
        "subscription__member_profile__user__full_name",
        "reason",
    )
    readonly_fields = ("created_at",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "subscription",
        "amount",
        "payment_method",
        "paid_at",
    )
    list_filter = ("payment_method", "paid_at")
    search_fields = (
        "subscription__member_profile__code",
        "subscription__member_profile__user__full_name",
        "subscription__member_profile__user__phone",
    )
    readonly_fields = (
        "payment_method",
        "paid_at",
    )