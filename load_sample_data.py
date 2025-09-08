import random
import string
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from products.models import Price, Product

Product.objects.all().delete()
Price.objects.all().delete()

super_user = User.objects.filter(is_superuser=True).first()
if not super_user:
    raise Exception("Super user not found.")


def generate_sku(prefix="GDB", length=6):
    return prefix + "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


today = timezone.now().date()
for i in range(1, 21):
    name = f"Product {i}Test"
    sku = generate_sku()
    description = f"This is a description for {name}."
    product = Product.objects.create(name=name, sku=sku, description=description, created_by=super_user)

    for j in range(3):
        start = today + timedelta(days=30 * j)
        end = start + timedelta(days=29) if j < 2 else None
        price_value = int(random.uniform(10, 500)) * 100
        Price.objects.create(product=product, amount=price_value, start_date=start, end_date=end)
