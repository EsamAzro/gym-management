from .exceptions import SubscriptionStateError
from .models import Subscription


ALLOWED_TRANSITIONS = {
    Subscription.Status.ACTIVE: {
        Subscription.Status.FROZEN,
        Subscription.Status.CANCELLED,
        Subscription.Status.EXPIRED,
    },
    Subscription.Status.FROZEN: {
        Subscription.Status.ACTIVE,
        Subscription.Status.CANCELLED,
    },
    Subscription.Status.EXPIRED: {Subscription.Status.ACTIVE},
    Subscription.Status.CANCELLED: set(),
}


def ensure_status_transition(subscription, target_status):
    allowed = ALLOWED_TRANSITIONS[subscription.status]
    if target_status not in allowed:
        raise SubscriptionStateError(
            f"لا يمكن تحويل حالة الاشتراك من {subscription.status} إلى {target_status}. "
            f"الحالات المسموحة: {', '.join(sorted(allowed)) or 'لا شيء'}"
        )
