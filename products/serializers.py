from rest_framework import serializers

from .models import Price, Product, WishList


class PriceSerializer(serializers.ModelSerializer):
    amount = serializers.IntegerField(min_value=0)

    class Meta:
        model = Price
        fields = ["id", "amount", "start_date", "end_date"]

    def validate(self, data):
        start_date = data.get("start_date")
        end_date = data.get("end_date")

        if end_date and end_date < start_date:
            raise serializers.ValidationError({"start_date": ["Start date must be before end date."]})

        return data


class ProductSerializer(serializers.ModelSerializer):
    current_price = PriceSerializer(read_only=True)
    users_added_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "sku", "description", "current_price", "users_added_count"]


class PriceByDaysQuerySerializer(serializers.Serializer):
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=True)

    def validate(self, data):
        if data["start_date"] > data["end_date"]:
            raise serializers.ValidationError({"start_date": ["Start date must be before end date."]})
        return data


class PriceByDaysSerializer(serializers.Serializer):
    day = serializers.DateField(required=True)
    price = serializers.IntegerField(min_value=0)


class WishListSerializer(serializers.ModelSerializer):
    class Meta:
        model = WishList
        fields = ["id", "name", "description", "created_at"]


class AddProductToWishlistSerializer(serializers.Serializer):
    product_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), allow_empty=False, write_only=True)
