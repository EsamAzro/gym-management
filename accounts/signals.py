from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import MemberProfile, User


@receiver(post_save, sender=User)
def create_member_profile_for_member(sender, instance, created, **kwargs):
    if kwargs.get("raw") or getattr(instance, "_skip_profile_signal", False):
        return
    if created and instance.role == User.Role.MEMBER:
        MemberProfile.objects.get_or_create(user=instance)