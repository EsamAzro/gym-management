from datetime import timedelta

from django.db import transaction

from .exceptions import (
    InvalidPaymentAmountError,
    SubscriptionFreezeLimitError,
    SubscriptionStateError,
)
from .models import Payment, Subscription, SubscriptionFreeze
from .state_machine import ensure_status_transition


@transaction.atomic
def subscription_activate(*, subscription):
    if subscription.status == Subscription.Status.ACTIVE:
        return subscription

    ensure_status_transition(subscription, Subscription.Status.ACTIVE)
    subscription.status = Subscription.Status.ACTIVE
    subscription.save(update_fields=["status", "updated_at"])
    return subscription


@transaction.atomic
def subscription_cancel(*, subscription):
    ensure_status_transition(subscription, Subscription.Status.CANCELLED)
    subscription.status = Subscription.Status.CANCELLED
    subscription.save(update_fields=["status", "updated_at"])
    return subscription


@transaction.atomic
def subscription_renew(*, subscription, plan=None):
    target_plan = plan or subscription.plan
    if subscription.status == Subscription.Status.CANCELLED:
        raise SubscriptionStateError("لا يمكن تجديد اشتراك ملغى.")

    ensure_status_transition(subscription, Subscription.Status.ACTIVE)

    subscription.plan = target_plan
    subscription.start_date = subscription.end_date
    subscription.end_date = subscription.start_date + timedelta(
        days=target_plan.duration_days
    )
    subscription.status = Subscription.Status.ACTIVE
    subscription.freezes_used = 0
    subscription.total_price = target_plan.price
    subscription.paid_amount = 0
    subscription.remaining_balance = target_plan.price
    subscription.save()
    return subscription


@transaction.atomic
def subscription_freeze(*, subscription, freeze_start, freeze_end, reason=""):
    if subscription.status != Subscription.Status.ACTIVE:
        raise SubscriptionStateError("يمكن تجميد اشتراك نشط فقط.")

    days_added = (freeze_end - freeze_start).days
    if days_added < 1:
        raise SubscriptionFreezeLimitError("فترة التجميد يجب أن تكون يوماً واحداً على الأقل.")

    if subscription.freezes_used >= subscription.plan.max_freezes:
        raise SubscriptionFreezeLimitError("وصل الاشتراك إلى الحد الأقصى لمرات التجميد.")

    if days_added > subscription.plan.max_freeze_days:
        raise SubscriptionFreezeLimitError("فترة التجميد تتجاوز الحد المسموح بالباقة.")

    freeze = SubscriptionFreeze(
        subscription=subscription,
        freeze_start=freeze_start,
        freeze_end=freeze_end,
        days_added=days_added,
        reason=reason,
    )
    freeze.save()

    subscription.freezes_used += 1
    subscription.end_date += timedelta(days=days_added)
    ensure_status_transition(subscription, Subscription.Status.FROZEN)
    subscription.status = Subscription.Status.FROZEN
    subscription.save(update_fields=[
        "freezes_used",
        "end_date",
        "status",
        "updated_at",
    ])
    return freeze


@transaction.atomic
def subscription_unfreeze(*, subscription):
    ensure_status_transition(subscription, Subscription.Status.ACTIVE)
    subscription.status = Subscription.Status.ACTIVE
    subscription.save(update_fields=["status", "updated_at"])
    return subscription


@transaction.atomic
def subscription_expire(*, subscription):
    ensure_status_transition(subscription, Subscription.Status.EXPIRED)
    subscription.status = Subscription.Status.EXPIRED
    subscription.save(update_fields=["status", "updated_at"])
    return subscription


@transaction.atomic
def payment_create(*, subscription, amount):
    if subscription.status == Subscription.Status.CANCELLED:
        raise SubscriptionStateError("لا يمكن تسجيل دفعة على اشتراك ملغى.")

    if amount <= 0:
        raise SubscriptionStateError("قيمة الدفعة يجب أن تكون أكبر من صفر.")

    if amount > subscription.remaining_balance:
        raise SubscriptionStateError("قيمة الدفعة تتجاوز الرصيد المتبقي.")

    return Payment.objects.create(
        subscription=subscription,
        amount=amount,
        payment_method=Payment.PaymentMethod.CASH,
    )
