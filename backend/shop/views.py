import logging

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from ledger.services import NotEnoughCoins
from users.permissions import IsBot

from .models import Order, Product
from .serializers import (
    CheckoutResultSerializer,
    CheckoutSerializer,
    OrderSerializer,
    PaymentSerializer,
    PreCheckoutSerializer,
    ProductSerializer,
    RefundSerializer,
)
from .services import stars, ton
from .services.orders import ShopError, create_order
from .services.telegram import TelegramError

logger = logging.getLogger(__name__)


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = {"code": "try_later"}


def language_of(request) -> str:
    return "ru" if request.headers.get("Accept-Language", "").startswith("ru") else "en"


class ProductListView(APIView):
    @extend_schema(responses=ProductSerializer(many=True))
    def get(self, request):
        products = Product.objects.filter(is_active=True)
        if not (settings.TON_WALLET or settings.EMULATOR):
            products = products.exclude(kind=Product.Kind.PHYSICAL)
        paid = Order.objects.filter(user=request.user, status=Order.Status.PAID)
        context = {
            "language": language_of(request),
            "paid": set(paid.values_list("product_id", flat=True)),
        }
        return Response(ProductSerializer(products, many=True, context=context).data)


class CheckoutView(APIView):
    @extend_schema(request=CheckoutSerializer, responses={201: CheckoutResultSerializer})
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = create_order(request.user.pk, **serializer.validated_data)
        except ShopError as error:
            return Response({"code": error.code}, status=status.HTTP_409_CONFLICT)
        except NotEnoughCoins:
            return Response({"code": "not_enough_coins"}, status=status.HTTP_409_CONFLICT)

        result = {"order": order}
        if order.method == Order.Method.STARS:
            try:
                result["invoice_link"] = stars.invoice_link(order, language_of(request))
            except TelegramError as error:
                logger.error("No invoice link for order %s: %s", order.code, error)
                raise ServiceUnavailable from error
        if order.method == Order.Method.TON:
            result["transfer"] = {
                "address": settings.TON_WALLET,
                "network": settings.TON_NETWORK,
                "amount": str(order.price),
                "payload": ton.comment_payload(order.code),
            }
        return Response(CheckoutResultSerializer(result).data, status=status.HTTP_201_CREATED)


class OrderView(APIView):
    """The state of one order. For TON it also looks at the chain."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "chain"

    @extend_schema(responses=OrderSerializer)
    def get(self, request, code):
        order = get_object_or_404(Order, code=code, user=request.user)
        if (
            order.method == Order.Method.TON
            and order.status == Order.Status.PENDING
            and settings.TON_WALLET
        ):
            try:
                ton.settle_orders([order])
            except ton.ChainUnavailable as error:
                logger.warning("TON check failed: %s", error)
                raise ServiceUnavailable from error
            order.refresh_from_db()
        return Response(OrderSerializer(order).data)


class BotView(APIView):
    authentication_classes = []
    permission_classes = [IsBot]
    serializer_class = None

    def validated(self, request) -> dict:
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class PreCheckoutView(BotView):
    serializer_class = PreCheckoutSerializer

    def post(self, request):
        return Response({"error": stars.pre_checkout_error(**self.validated(request))})


class PaymentView(BotView):
    serializer_class = PaymentSerializer

    def post(self, request):
        try:
            order = stars.apply_payment(**self.validated(request))
        except stars.PaymentMismatch as error:
            # Money came in but there is nothing to give for it: a person must look.
            logger.error("%s", error)
            return Response({"code": "mismatch"}, status=status.HTTP_409_CONFLICT)
        return Response({"status": order.status, "coins": order.coins})


class RefundView(BotView):
    serializer_class = RefundSerializer

    def post(self, request):
        stars.apply_refund(**self.validated(request))
        return Response({"status": "ok"})
