from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.files import connect_image_cleanup

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid="create-profile-for-new-user")
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(
            user=instance,
            defaults={"role": Profile.Role.ADMIN if instance.is_staff else Profile.Role.STUDENT},
        )


connect_image_cleanup(Profile, "avatar")
