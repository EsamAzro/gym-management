from django.core.exceptions import ValidationError


class SubscriptionStateError(ValidationError):
    pass


class SubscriptionFreezeLimitError(ValidationError):
    pass


class InvalidPaymentAmountError(ValidationError):
    pass
