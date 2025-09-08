from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from products.models import Price, Product, WishList

User = get_user_model()


class PermissionsTests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="user1", password="pass1")
        self.user2 = User.objects.create_user(username="user2", password="pass2")

        self.product1 = Product.objects.create(name="Product 1", sku="P1", created_by=self.user1)
        self.product2 = Product.objects.create(name="Product 2", sku="P2", created_by=self.user2)

        # Price for product1
        self.price1 = Price.objects.create(
            product=self.product1, amount=10, start_date=date.today(), end_date=date.today() + timedelta(days=5)
        )
        self.price1 = Price.objects.create(
            product=self.product1,
            amount=15,
            start_date=date.today() + timedelta(days=6),
            end_date=date.today() + timedelta(days=8),
        )
        # Wishlist for user1
        self.wishlist1 = WishList.objects.create(name="Wishlist 1", user=self.user1)
        self.wishlist2 = WishList.objects.create(name="Wishlist 2", user=self.user2)

        self.client = APIClient()

    def test_delete_product_not_owned(self):
        """User should not be able to delete a product they do not own"""
        self.client.force_authenticate(user=self.user1)
        url = reverse("products-detail", args=[self.product2.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_add_price_to_product_not_owned(self):
        """User should not be able to add a price to a product they do not own"""
        self.client.force_authenticate(user=self.user1)
        url = reverse("product-prices-list", args=[self.product2.id])
        data = {"amount": 20, "start_date": datetime.today()}
        response = self.client.post(url, data, format="json")
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

    def test_add_product_to_wishlist_not_owned(self):
        """User should not be able to add products to a wishlist they do not own"""
        self.client.force_authenticate(user=self.user1)
        url = reverse("wishlists-add-products", args=[self.wishlist2.id])
        data = {"product_ids": [self.product1.id]}
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_prices_by_days(self):
        self.client.force_authenticate(user=self.user1)
        url = reverse("products-prices-by-days", args=[self.product1.id])
        response = self.client.get(url, {"start_date": date.today(), "end_date": date.today() + timedelta(days=10)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIsInstance(data, list)
        for index, item in enumerate(data):
            self.assertEqual(item["day"], str(date.today() + timedelta(days=index)))
            if index <= 5:
                self.assertEqual(item["price"], 10)
            elif index < 9:
                self.assertEqual(item["price"], 15)
            else:
                self.assertEqual(item["price"], None)
