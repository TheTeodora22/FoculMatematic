from django.contrib.auth.models import User
from django.conf import settings
from django.core.management import call_command
from django.db.models.signals import post_save
from django.dispatch import receiver

from .utils import get_or_create_profile


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, **kwargs):
    get_or_create_profile(instance)


def ensure_dev_users(sender, using, **kwargs):
    if settings.DEBUG:
        call_command("seed_dev_users", database=using, verbosity=0)
    else:
        # A copied development database must not retain public credentials.
        # Preserve accounts whose owners have already changed their passwords.
        for username, password in (
            ("demo", "DemoMatematic123!"), ("admin", "AdminMatematic123!"),
        ):
            user = User.objects.using(using).filter(username=username).first()
            if user and user.check_password(password):
                user.set_unusable_password()
                user.is_active = False
                user.save(using=using, update_fields=["password", "is_active"])
