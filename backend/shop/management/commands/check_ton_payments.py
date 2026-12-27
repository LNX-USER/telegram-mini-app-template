from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from shop.models import Order
from shop.services.ton import ChainUnavailable, settle_orders


class Command(BaseCommand):
    help = "Finds TON transfers for orders whose buyer closed the app too early."

    def handle(self, **options):
        if not settings.TON_WALLET:
            return
        orders = Order.objects.filter(
            method=Order.Method.TON,
            status=Order.Status.PENDING,
            created_at__gte=timezone.now() - timedelta(days=3),
        )
        try:
            self.stdout.write(f"Settled: {settle_orders(list(orders))}")
        except ChainUnavailable as error:
            self.stderr.write(f"TON network is unavailable: {error}")
