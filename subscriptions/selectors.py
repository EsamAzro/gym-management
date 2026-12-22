from django.db.models import QuerySet

from .models import Subscription


def subscriptions_for_member(*, member_profile) -> QuerySet[Subscription]:
    return Subscription.objects.filter(member_profile=member_profile)


def subscriptions_by_status(*, status) -> QuerySet[Subscription]:
    return Subscription.objects.filter(status=status)
