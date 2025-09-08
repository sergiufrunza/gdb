from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase

from products.models import Price, Product
from products.utils.pricing import get_overlapping_prices


class PricingTestCase(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(username="testuser", email="test@test.com", password="1234@123")
        self.product = Product.objects.create(name="Test Product", created_by=self.user)

    def assertPrice(self, price, start, end, value) -> None:
        self.assertEqual(price.start_date, start)
        self.assertEqual(price.end_date, end)
        self.assertEqual(price.amount, value)

    def test_case_full_overwrite_infinite_over_infinite(self) -> None:
        """New interval fully covers the old one - old end infinite new end infinite"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 3), end_date=None)
        new_price = {"product": self.product, "start_date": date(2025, 7, 1), "end_date": None, "amount": 15}

        Price.objects.create(**new_price)
        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 7, 1), None, 15)

    def test_case_full_overwrite_infinite_over_finite(self) -> None:
        """New interval fully covers the old one - old end finite, new end infinite"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 9), end_date=date(2025, 7, 28))
        new_price = {"product": self.product, "start_date": date(2025, 7, 1), "end_date": None, "amount": 15}
        Price.objects.create(**new_price)
        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 7, 1), None, 15)

    def test_case_full_overwrite_finite_over_finite(self) -> None:
        """New interval fully covers the old one - both finite"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 9), end_date=date(2025, 7, 28))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 7, 1),
            "end_date": date(2025, 8, 20),
            "amount": 15,
        }
        Price.objects.create(**new_price)
        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 7, 1), date(2025, 8, 20), 15)

    def test_case_inside_existing(self) -> None:
        """New interval is completely inside an existing one"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 30))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 10),
            "end_date": date(2025, 6, 20),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 9), 10)
        self.assertPrice(prices[1], date(2025, 6, 10), date(2025, 6, 20), 15)
        self.assertPrice(prices[2], date(2025, 6, 21), date(2025, 6, 30), 10)

    def test_case_inside_existing_same_price(self) -> None:
        """New interval is completely inside an existing one with same price"""
        Price.objects.create(product=self.product, amount=15, start_date=date(2025, 6, 1), end_date=date(2025, 6, 30))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 10),
            "end_date": date(2025, 6, 20),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 30), 15)

    def test_case_overlap_start(self) -> None:
        """New interval overlaps only the start of old one"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 5), end_date=date(2025, 6, 30))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 1),
            "end_date": date(2025, 6, 10),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 10), 15)
        self.assertPrice(prices[1], date(2025, 6, 11), date(2025, 6, 30), 10)

    def test_case_overlap_start_same_price(self) -> None:
        """New interval overlaps start of old one, same price"""
        Price.objects.create(product=self.product, amount=15, start_date=date(2025, 6, 5), end_date=date(2025, 6, 30))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 1),
            "end_date": date(2025, 6, 10),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 30), 15)

    def test_case_overlap_end(self) -> None:
        """New interval overlaps only the end of old one"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 20))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 15),
            "end_date": date(2025, 6, 30),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 14), 10)
        self.assertPrice(prices[1], date(2025, 6, 15), date(2025, 6, 30), 15)

    def test_case_overlap_end_new_is_infinite(self) -> None:
        """New interval overlaps only the end and new is infinit time price"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 20))
        new_price = {"product": self.product, "start_date": date(2025, 6, 15), "end_date": None, "amount": 15}

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 14), 10)
        self.assertPrice(prices[1], date(2025, 6, 15), None, 15)

    def test_case_overlap_end_same_price(self) -> None:
        """New interval overlaps end of old one, same price"""
        Price.objects.create(product=self.product, amount=15, start_date=date(2025, 6, 1), end_date=date(2025, 6, 20))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 15),
            "end_date": date(2025, 6, 30),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 30), 15)

    def test_case_new_wraps_existing(self) -> None:
        """New interval wraps entirely around old one"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 10), end_date=date(2025, 6, 20))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 5),
            "end_date": date(2025, 6, 25),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 5), date(2025, 6, 25), 15)

    def test_case_touching(self) -> None:
        """New interval touches the old one (start = old_end + 1)"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 10))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 11),
            "end_date": date(2025, 6, 20),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 10), 10)
        self.assertPrice(prices[1], date(2025, 6, 11), date(2025, 6, 20), 15)

    def test_case_exact_match(self) -> None:
        """New interval is exactly equal to the old one"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 15))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 1),
            "end_date": date(2025, 6, 15),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 15), 15)

    def test_case_same_start_new_infinite(self) -> None:
        """Both intervals start at same time, new one is infinite"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 15))
        new_price = {"product": self.product, "start_date": date(2025, 6, 1), "end_date": None, "amount": 15}

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 6, 1), None, 15)

    def test_case_infinite_old_new_infinite_later_start(self) -> None:
        """Old interval is infinite, new interval is also infinite but starts later"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=None)
        new_price = {"product": self.product, "start_date": date(2025, 6, 15), "end_date": None, "amount": 15}
        Price.objects.create(**new_price)
        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 14), 10)
        self.assertPrice(prices[1], date(2025, 6, 15), None, 15)

    def test_case_inside_existing_infinite(self) -> None:
        """Old is infinite, new is inside"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=None)
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 10),
            "end_date": date(2025, 6, 20),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 9), 10)
        self.assertPrice(prices[1], date(2025, 6, 10), date(2025, 6, 20), 15)
        self.assertPrice(prices[2], date(2025, 6, 21), None, 10)

    def test_case_new_overlap_srat_old_infinite(self) -> None:
        """New price partially overlaps with old infinite interval"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 15), end_date=None)
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 1),
            "end_date": date(2025, 6, 21),
            "amount": 15,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 21), 15)
        self.assertPrice(prices[1], date(2025, 6, 22), None, 10)

    def test_case_full_overwrite_multiple(self) -> None:
        """New interval fully covers multiple old intervals"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 1), end_date=date(2025, 7, 10))
        Price.objects.create(product=self.product, amount=20, start_date=date(2025, 7, 11), end_date=date(2025, 7, 20))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 7, 1),
            "end_date": date(2025, 7, 31),
            "amount": 30,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product)
        self.assertEqual(prices.count(), 1)
        self.assertPrice(prices[0], date(2025, 7, 1), date(2025, 7, 31), 30)

    def test_case_partial_overlap_two_intervals(self) -> None:
        """New interval overlaps start of one and end of another"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 1), end_date=date(2025, 7, 10))
        Price.objects.create(product=self.product, amount=20, start_date=date(2025, 7, 20), end_date=date(2025, 7, 30))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 7, 5),
            "end_date": date(2025, 7, 25),
            "amount": 30,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 7, 1), date(2025, 7, 4), 10)
        self.assertPrice(prices[1], date(2025, 7, 5), date(2025, 7, 25), 30)
        self.assertPrice(prices[2], date(2025, 7, 26), date(2025, 7, 30), 20)

    def test_case_intervals_touching_each_other(self) -> None:
        """Two old intervals touch exactly; new overlaps both slightly"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 1), end_date=date(2025, 7, 10))
        Price.objects.create(product=self.product, amount=20, start_date=date(2025, 7, 11), end_date=date(2025, 7, 20))
        new_price = {
            "product": self.product,
            "start_date": date(2025, 7, 10),
            "end_date": date(2025, 7, 11),
            "amount": 30,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 7, 1), date(2025, 7, 9), 10)
        self.assertPrice(prices[1], date(2025, 7, 10), date(2025, 7, 11), 30)
        self.assertPrice(prices[2], date(2025, 7, 12), date(2025, 7, 20), 20)

    def test_case_split_open_ended_by_finite(self) -> None:
        """New interval is in middle of infinite old"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=None)
        new_price = {
            "product": self.product,
            "start_date": date(2025, 7, 1),
            "end_date": date(2025, 7, 10),
            "amount": 20,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 30), 10)
        self.assertPrice(prices[1], date(2025, 7, 1), date(2025, 7, 10), 20)
        self.assertPrice(prices[2], date(2025, 7, 11), None, 10)

    def test_case_new_completely_before_infinite(self) -> None:
        """New interval is completely before old infinite interval"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 7, 15), end_date=None)
        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 1),
            "end_date": date(2025, 6, 30),
            "amount": 20,
        }

        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 2)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 30), 20)
        self.assertPrice(prices[1], date(2025, 7, 15), None, 10)

    def test_case_multiple_complex_overlaps(self) -> None:
        """New interval overlaps multiple old intervals with mix of finite/infinit and different prices"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 10))
        Price.objects.create(product=self.product, amount=20, start_date=date(2025, 6, 11), end_date=date(2025, 6, 20))
        Price.objects.create(product=self.product, amount=30, start_date=date(2025, 6, 21), end_date=None)  # infinit

        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 5),
            "end_date": date(2025, 6, 25),
            "amount": 50,
        }
        Price.objects.create(**new_price)
        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)
        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 4), 10)
        self.assertPrice(prices[1], date(2025, 6, 5), date(2025, 6, 25), 50)
        self.assertPrice(prices[2], date(2025, 6, 26), None, 30)

    def test_case_same_start_end(self) -> None:
        """New interval is a single day within a larger old interval"""
        Price.objects.create(product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 10))

        new_price = {
            "product": self.product,
            "start_date": date(2025, 6, 5),
            "end_date": date(2025, 6, 5),
            "amount": 15,
        }
        Price.objects.create(**new_price)

        prices = Price.objects.filter(product=self.product).order_by("start_date")
        self.assertEqual(prices.count(), 3)

        self.assertPrice(prices[0], date(2025, 6, 1), date(2025, 6, 4), 10)
        self.assertPrice(prices[1], date(2025, 6, 5), date(2025, 6, 5), 15)
        self.assertPrice(prices[2], date(2025, 6, 6), date(2025, 6, 10), 10)

    def test_overlapping_cases(self):
        self.p1 = Price.objects.create(
            product=self.product, amount=10, start_date=date(2025, 6, 1), end_date=date(2025, 6, 10)
        )
        self.p2 = Price.objects.create(
            product=self.product, amount=20, start_date=date(2025, 6, 15), end_date=date(2025, 6, 20)
        )
        self.p3 = Price.objects.create(
            product=self.product,
            amount=30,
            start_date=date(2025, 6, 25),
            end_date=None,  # infinit
        )
        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 5), date(2025, 6, 7))
        self.assertEqual(list(overlaps), [self.p1])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 5), date(2025, 6, 12))
        self.assertEqual(list(overlaps), [self.p1])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 8), date(2025, 6, 18))
        self.assertEqual(list(overlaps), [self.p1, self.p2])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 1), date(2025, 6, 25))
        self.assertEqual(list(overlaps), [self.p1, self.p2, self.p3])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 10), date(2025, 6, 15))
        self.assertEqual(list(overlaps), [self.p1, self.p2])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 28), None)
        self.assertEqual(list(overlaps), [self.p3])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 18), None)
        self.assertEqual(list(overlaps), [self.p2, self.p3])

        overlaps = get_overlapping_prices(self.product.id, date(2025, 6, 21), date(2025, 6, 24))
        self.assertEqual(list(overlaps), [])
