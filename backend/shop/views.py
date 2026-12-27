from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from config.views import OpenView
from telegram.bot_view import BotView

from .models import Order, Product
from .serializers import (
    CheckoutResultSerializer,
    CheckoutSerializer,
    ManifestSerializer,
    OrderSerializer,
    PaymentSerializer,
    PreCheckoutSerializer,
    ProductSerializer,
    RefundSerializer,
)
from .services import stars, ton
from .services.orders import create_order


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
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "checkout"

    @extend_schema(request=CheckoutSerializer, responses={201: CheckoutResultSerializer})
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = create_order(request.user.pk, **serializer.validated_data)

        result = {"order": order}
        if order.method == Order.Method.STARS:
            result["invoice_link"] = stars.invoice_link(order, language_of(request))
        elif order.method == Order.Method.TON:
            result["transfer"] = ton.transfer_for(order)
        return Response(CheckoutResultSerializer(result).data, status=status.HTTP_201_CREATED)


class OrderView(APIView):
    @extend_schema(responses=OrderSerializer)
    def get(self, request, code):
        order = get_object_or_404(Order, code=code, user=request.user)
        return Response(OrderSerializer(ton.refresh(order)).data)


class TonConnectManifestView(OpenView):
    """Tells a wallet which app asks for the payment."""

    @extend_schema(responses=ManifestSerializer)
    def get(self, request):
        origin = request.build_absolute_uri("/").rstrip("/")
        manifest = {"url": origin, "name": settings.APP_NAME, "iconUrl": f"{origin}/icon.png"}
        # Some wallets are web pages and read this file from their own domain.
        return Response(manifest, headers={"Access-Control-Allow-Origin": "*"})


class PreCheckoutView(BotView):
    serializer_class = PreCheckoutSerializer

    def post(self, request):
        return Response({"error": stars.pre_checkout_error(**self.validated(request))})


class PaymentView(BotView):
    serializer_class = PaymentSerializer

    def post(self, request):
        order = stars.apply_payment(**self.validated(request))
        return Response({"status": order.status, "coins": order.coins})


class RefundView(BotView):
    serializer_class = RefundSerializer

    def post(self, request):
        stars.apply_refund(**self.validated(request))
        return Response({"status": "ok"})
