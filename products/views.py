from django.db import IntegrityError
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from utils.responses import DetailResponseSerializer

from .models import Price, Product, WishList
from .permissions import IsProductOwner, IsProductPriceOwner, IsWishListOwner
from .serializers import (
    AddProductToWishlistSerializer,
    PriceByDaysQuerySerializer,
    PriceByDaysSerializer,
    PriceSerializer,
    ProductSerializer,
    WishListSerializer,
)
from .utils.pricing import get_product_price_by_days


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer

    def get_queryset(self):
        today = timezone.now().date()
        return (
            Product.objects.annotate(users_added_count=Count("wishlists__user", distinct=True))
            .prefetch_related(
                Prefetch(
                    "prices",
                    queryset=Price.objects.filter(start_date__lte=today).filter(
                        Q(end_date__gte=today) | Q(end_date__isnull=True)
                    ),
                    to_attr="_current_price",
                )
            )
            .prefetch_related("wishlists")
        )

    def get_permissions(self):
        if self.action == "my_products":
            return [IsAuthenticated()]
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), IsProductOwner()]

    @extend_schema(parameters=[PriceByDaysQuerySerializer], responses={status.HTTP_200_OK: PriceByDaysSerializer})
    @action(detail=True, methods=["get"], url_path="prices-by-days")
    def prices_by_days(self, request, pk=None):
        product = self.get_object()
        serializer = PriceByDaysQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        start_date = serializer.validated_data["start_date"]
        end_date = serializer.validated_data["end_date"]
        data = get_product_price_by_days(product.id, start_date=start_date, end_date=end_date)
        return Response(PriceByDaysSerializer(data, many=True).data)

    @action(detail=False, methods=["get"], url_path="my-products")
    def my_products(self, request, pk=None):
        products = self.get_queryset().filter(created_by_id=request.user.id)
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PriceViewSet(viewsets.ModelViewSet):
    serializer_class = PriceSerializer
    http_method_names = ["get", "post", "put", "patch"]
    _product = None

    def get_product(self):
        if not self._product:
            product_id = self.kwargs.get("product_pk")
            self._product = get_object_or_404(Product, pk=product_id)
        return self._product

    def get_queryset(self):
        product = self.get_product()
        return Price.objects.filter(product=product)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), IsProductPriceOwner()]

    def perform_create(self, serializer):
        serializer.save(product=self.get_product())

    def perform_update(self, serializer):
        serializer.save(product=self.get_product())


class WishListViewSet(viewsets.ModelViewSet):
    serializer_class = WishListSerializer
    permission_classes = [IsAuthenticated, IsWishListOwner]
    queryset = WishList.objects.all()

    def get_queryset(self):
        if self.action == "list":
            return WishList.objects.filter(user=self.request.user)
        return super().get_queryset()

    def perform_create(self, serializer):
        try:
            serializer.save(user=self.request.user)
        except IntegrityError:
            raise ValidationError({"detail": "Wishlist with this name already exists for this user."}) from None

    @extend_schema(request=AddProductToWishlistSerializer, responses={status.HTTP_200_OK: ProductSerializer(many=True)})
    @action(detail=True, methods=["get"], url_path="products")
    def get_products(self, request, pk=None):
        wishlist = self.get_object()
        products = wishlist.products.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=AddProductToWishlistSerializer,
        responses={status.HTTP_200_OK: DetailResponseSerializer, status.HTTP_400_BAD_REQUEST: DetailResponseSerializer},
    )
    @action(detail=True, methods=["post"], url_path="add-products")
    def add_products(self, request, pk=None):
        wishlist = self.get_object()
        serializer = AddProductToWishlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            wishlist.products.add(*serializer.validated_data["product_ids"])
        except IntegrityError:
            return Response({"detail": "One or more products do not exist"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "Products added successfully"}, status=status.HTTP_200_OK)

    @extend_schema(request=AddProductToWishlistSerializer, responses={status.HTTP_200_OK: DetailResponseSerializer})
    @action(detail=True, methods=["post"], url_path="remove-products")
    def remove_products(self, request, pk=None):
        wishlist = self.get_object()
        serializer = AddProductToWishlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wishlist.products.remove(*serializer.validated_data["product_ids"])
        return Response({"detail": "Products removed from wishlist"}, status=status.HTTP_200_OK)
