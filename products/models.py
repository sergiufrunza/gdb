from django.contrib.auth.models import User
from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="products")

    def __str__(self) -> str:
        return f"{self.name} [{self.sku}]"

    @property
    def current_price(self):
        if hasattr(self, "_current_price") and self._current_price:
            return self._current_price[0]
        return None


class Price(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="prices")
    amount = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.product.name} - {self.amount} ({self.start_date} - {self.end_date})"


class PriceChangeHistory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="price_histories")
    old_amount = models.PositiveIntegerField()
    new_amount = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.product.name} - {self.changed_at}"


class WishList(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlists")
    products = models.ManyToManyField(Product, related_name="wishlists")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "name"], name="uq_wishlist_user_name")]

    def __str__(self) -> str:
        return f"{self.name} [{self.user_id}]"
