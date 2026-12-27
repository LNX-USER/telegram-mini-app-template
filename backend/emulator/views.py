"""Plays the part of Telegram on a developer machine.

These endpoints are added only when settings.EMULATOR is on. They sign users
in and mark orders as paid without money, so never include them elsewhere.
"""

import uuid

from django.conf import settings
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.models import Order
from shop.services import stars
from shop.services.orders import mark_paid
from users.services.init_data import sign_init_data


class DevView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


class InitDataView(DevView):
    def get(self, request):
        user = {
            "id": int(request.query_params.get("id", 1)),
            "first_name": request.query_params.get("name", "Alex"),
            "username": request.query_params.get("username", "alex"),
            "language_code": request.query_params.get("language", "en"),
        }
        start_param = request.query_params.get("start_param", "")
        return Response(
            {"init_data": sign_init_data(user, settings.TELEGRAM_BOT_TOKEN, start_param)}
        )


class InvoiceView(DevView):
    """What the payment sheet shows, and what happens when it is confirmed."""

    def get(self, request, code):
        order = get_object_or_404(Order, code=code, method=Order.Method.STARS)
        return Response(
            {
                "title": {"en": order.product.title_en, "ru": order.product.title_ru},
                "stars": order.price,
            }
        )

    def post(self, request, code):
        order = get_object_or_404(Order, code=code, method=Order.Method.STARS)
        payment = {
            "code": code,
            "user_id": order.user_id,
            "currency": stars.CURRENCY,
            "amount": order.price,
        }
        # The same two steps that the real bot goes through.
        error = stars.pre_checkout_error(**payment)
        if error:
            return Response({"error": error}, status=status.HTTP_409_CONFLICT)
        stars.apply_payment(**payment, charge_id=f"dev-{uuid.uuid4().hex}")
        return Response({"status": "paid"})


class TransferView(DevView):
    """Pretends that a TON transfer has arrived."""

    def post(self, request, code):
        order = get_object_or_404(Order, code=code, method=Order.Method.TON)
        mark_paid(order.code, f"dev-{uuid.uuid4().hex}")
        return Response({"status": "paid"})
