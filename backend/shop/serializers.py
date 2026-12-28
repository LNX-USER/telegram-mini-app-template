from rest_framework import serializers

from .models import Order, Product


class ProductSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()
    text = serializers.SerializerMethodField()
    owned = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "slug",
            "kind",
            "title",
            "text",
            "image",
            "coins",
            "price_stars",
            "price_coins",
            "price_ton",
            "owned",
        )
        # "4.5", not "4.500000000".
        extra_kwargs = {"price_ton": {"normalize_output": True}}

    def get_title(self, product) -> str:
        return product.words(self.context["language"])[0]

    def get_text(self, product) -> str:
        return product.words(self.context["language"])[1]

    def get_owned(self, product) -> bool:
        return product.once and product.pk in self.context["paid"]


class CheckoutSerializer(serializers.Serializer):
    product = serializers.SlugField()
    method = serializers.ChoiceField(choices=Order.Method.choices)
    delivery = serializers.CharField(max_length=500, allow_blank=True, default="")

    def validate_product(self, slug) -> Product:
        product = Product.objects.filter(slug=slug, is_active=True).first()
        if product is None:
            raise serializers.ValidationError("No such product.", code="does_not_exist")
        return product


class TransferSerializer(serializers.Serializer):
    """What TON Connect needs to send the payment."""

    address = serializers.CharField()
    network = serializers.CharField()
    amount = serializers.CharField(help_text="In nanotons.")
    payload = serializers.CharField()


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("code", "method", "status", "price", "coins")


class CheckoutResultSerializer(serializers.Serializer):
    order = OrderSerializer()
    invoice_link = serializers.CharField(required=False)
    transfer = TransferSerializer(required=False)


class ManifestSerializer(serializers.Serializer):
    url = serializers.CharField()
    name = serializers.CharField()
    iconUrl = serializers.CharField()


class PreCheckoutSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=128)
    user_id = serializers.IntegerField()
    currency = serializers.CharField(max_length=8)
    amount = serializers.IntegerField()


class PaymentSerializer(PreCheckoutSerializer):
    charge_id = serializers.CharField(max_length=255)


class RefundSerializer(serializers.Serializer):
    charge_id = serializers.CharField(max_length=255)
