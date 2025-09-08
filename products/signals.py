from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import Price
from .utils.pricing import perform_pre_save_price


@receiver(pre_save, sender=Price)
def before_price_create(sender, instance: Price, **kwargs) -> None:
    perform_pre_save_price(instance)
