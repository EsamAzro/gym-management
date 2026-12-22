from decimal import Decimal
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import MemberProfile, User

from .models import Payment, Subscription, SubscriptionFreeze, SubscriptionPlan
from .exceptions import SubscriptionFreezeLimitError, SubscriptionStateError
from .selectors import subscriptions_by_status, subscriptions_for_member
from .services import (
    payment_create,
    subscription_cancel,
    subscription_expire,
    subscription_freeze,
    subscription_renew,
    subscription_unfreeze,
)


class SubscriptionPlanTests(TestCase):
    def test_create_valid_subscription_plan(self):
        plan = SubscriptionPlan.objects.create(
            name="Monthly",
            duration_days=30,
            price=Decimal("49.99"),
            max_freezes=2,
            max_freeze_days=15,
        )

        self.assertEqual(str(plan), "Monthly")
        self.assertTrue(plan.is_active)

    def test_duration_must_be_greater_than_zero(self):
        plan = SubscriptionPlan(
            name="Invalid",
            duration_days=0,
            price=Decimal("20.00"),
        )

        with self.assertRaises(ValidationError):
            plan.full_clean()


class SubscriptionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            full_name="Test Member",
            phone="SUB-001",
            role=User.Role.MEMBER,
        )
        self.member_profile = MemberProfile.objects.get(user=self.user)
        self.plan = SubscriptionPlan.objects.create(
            name="Monthly",
            duration_days=30,
            price=Decimal("49.99"),
            max_freezes=1,
            max_freeze_days=10,
        )

    def test_create_subscription_with_calculated_fields(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)
        self.assertEqual(subscription.total_price, Decimal("49.99"))
        self.assertEqual(subscription.remaining_balance, Decimal("49.99"))
        self.assertEqual(
            subscription.end_date,
            subscription.start_date + timedelta(days=30),
        )

    def test_paid_amount_cannot_exceed_total_price(self):
        subscription = Subscription(
            member_profile=self.member_profile,
            plan=self.plan,
            paid_amount=Decimal("50.00"),
        )

        with self.assertRaises(ValidationError):
            subscription.full_clean()

    def test_freezes_used_cannot_exceed_plan_limit(self):
        subscription = Subscription(
            member_profile=self.member_profile,
            plan=self.plan,
            freezes_used=1,
        )
        self.plan.max_freezes = 0

        with self.assertRaises(ValidationError):
            subscription.full_clean()

    def test_create_freeze_with_valid_period(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        freeze = SubscriptionFreeze.objects.create(
            subscription=subscription,
            freeze_start=date(2026, 1, 1),
            freeze_end=date(2026, 1, 11),
            days_added=10,
        )

        self.assertEqual(freeze.days_added, 10)
        self.assertEqual(freeze.freeze_end - freeze.freeze_start, timedelta(days=10))

    def test_create_cash_payment_updates_subscription_balance(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        payment = Payment.objects.create(
            subscription=subscription,
            amount=Decimal("20.00"),
        )

        subscription.refresh_from_db()
        self.assertEqual(payment.payment_method, Payment.PaymentMethod.CASH)
        self.assertEqual(subscription.paid_amount, Decimal("20.00"))
        self.assertEqual(subscription.remaining_balance, Decimal("29.99"))

    def test_payment_cannot_exceed_remaining_balance(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        payment = Payment(
            subscription=subscription,
            amount=Decimal("50.00"),
        )

        with self.assertRaises(ValidationError):
            payment.full_clean()

    def test_freeze_updates_status_end_date_and_freezes_used(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        original_end_date = subscription.end_date

        freeze = subscription_freeze(
            subscription=subscription,
            freeze_start=date(2026, 1, 1),
            freeze_end=date(2026, 1, 11),
            reason="Travel",
        )
        subscription.refresh_from_db()

        self.assertEqual(freeze.days_added, 10)
        self.assertEqual(subscription.status, Subscription.Status.FROZEN)
        self.assertEqual(subscription.freezes_used, 1)
        self.assertEqual(subscription.end_date, original_end_date + timedelta(days=10))

    def test_freeze_limit_is_enforced(self):
        self.plan.max_freezes = 0
        self.plan.save(update_fields=["max_freezes"])
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        with self.assertRaises(SubscriptionFreezeLimitError):
            subscription_freeze(
                subscription=subscription,
                freeze_start=date(2026, 2, 1),
                freeze_end=date(2026, 2, 11),
            )

    def test_unfreeze_returns_subscription_to_active(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        subscription_freeze(
            subscription=subscription,
            freeze_start=date(2026, 1, 1),
            freeze_end=date(2026, 1, 11),
        )

        subscription_unfreeze(subscription=subscription)
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)

    def test_cancelled_subscription_cannot_be_unfrozen(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        subscription_cancel(subscription=subscription)

        with self.assertRaises(SubscriptionStateError):
            subscription_unfreeze(subscription=subscription)

    def test_expire_and_renew_reset_cycle(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )
        subscription_expire(subscription=subscription)
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, Subscription.Status.EXPIRED)

        renewed = subscription_renew(subscription=subscription)
        self.assertEqual(renewed.status, Subscription.Status.ACTIVE)
        self.assertEqual(renewed.freezes_used, 0)
        self.assertEqual(renewed.remaining_balance, Decimal("49.99"))

    def test_payment_service_updates_balance(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        payment = payment_create(
            subscription=subscription,
            amount=Decimal("10.00"),
        )
        subscription.refresh_from_db()

        self.assertEqual(payment.amount, Decimal("10.00"))
        self.assertEqual(subscription.paid_amount, Decimal("10.00"))
        self.assertEqual(subscription.remaining_balance, Decimal("39.99"))

    def test_price_and_freeze_limits_must_not_be_negative(self):
        plan = SubscriptionPlan(
            name="Invalid",
            duration_days=30,
            price=Decimal("-1.00"),
            max_freezes=-1,
            max_freeze_days=-1,
        )
        with self.assertRaises(ValidationError):
            plan.full_clean()

    def test_select_subscriptions_for_member(self):
        subscription = Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        selected = subscriptions_for_member(member_profile=self.member_profile)

        self.assertEqual(list(selected), [subscription])

    def test_select_subscriptions_by_status(self):
        Subscription.objects.create(
            member_profile=self.member_profile,
            plan=self.plan,
        )

        selected = subscriptions_by_status(status=Subscription.Status.ACTIVE)

        self.assertEqual(selected.count(), 1)
