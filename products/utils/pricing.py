from datetime import date, timedelta

from django.db import connection, transaction
from django.db.models import Q, QuerySet

from products.models import Price, PriceChangeHistory


def get_overlapping_prices(
    product_id: int, new_start: date, new_end: date | None, self_pk: int | None = None
) -> QuerySet[Price]:
    prices = (
        Price.objects.filter(product_id=product_id)
        .filter(Q(end_date__gte=new_start) | Q(end_date__isnull=True))
        .exclude(pk=self_pk)
    )
    if new_end:
        return prices.filter(start_date__lte=new_end).order_by("end_date")
    return prices.order_by("end_date")


def get_product_price_by_days(product_id, start_date, end_date):
    with connection.cursor() as cursor:
        cursor.execute(
            """
                       SELECT d.day, p.amount
                       FROM generate_series(%s::date, %s::date, interval '1 day') AS d(day)
                                LEFT JOIN products_price p
                                          ON p.product_id = %s
                                              AND p.start_date <= d.day
                                              AND (p.end_date >= d.day OR p.end_date IS NULL)
                       ORDER BY d.day
                       """,
            [start_date, end_date, product_id],
        )
        return [
            {"day": day.date(), "price": float(round(price, 2)) if price else None} for day, price in cursor.fetchall()
        ]


def perform_pre_save_price(instance: Price):
    product_id = instance.product_id
    new_start = instance.start_date
    new_end = instance.end_date
    new_price = instance.amount
    overlapping_prices = get_overlapping_prices(product_id, new_start, new_end, instance.pk)
    price_adjustments = []
    price_histories = []
    if instance.pk:
        old_instance = Price.objects.filter(pk=instance.pk).only("amount", "start_date", "end_date").first()
        if old_instance:
            price_histories.append(
                _prepare_price_history_segment(
                    product_id, old_instance.amount, new_price, old_instance.start_date, old_instance.end_date
                )
            )
    for price in overlapping_prices:
        old_start, old_end, old_price = price.start_date, price.end_date, price.amount
        price_histories.append(_prepare_price_history_segment(product_id, old_price, new_price, old_start, old_end))
        if _is_fully_overwritten(new_start, new_end, old_start, old_end):
            continue

        if _is_fully_inside(new_start, new_end, old_start, old_end):
            if old_price == new_price:
                instance.start_date = old_start
                instance.end_date = old_end
            else:
                price_adjustments.append(
                    _prepare_price_segment(product_id, old_price, old_start, new_start - timedelta(days=1))
                )
                if new_end:
                    price_adjustments.append(
                        _prepare_price_segment(product_id, old_price, new_end + timedelta(days=1), old_end)
                    )
            continue

        if _is_overlaps_start(new_start, new_end, old_start, old_end):
            if old_price == new_price:
                instance.start_date = min(new_start, old_start)
                instance.end_date = old_end
            else:
                price_adjustments.append(
                    _prepare_price_segment(product_id, old_price, new_end + timedelta(days=1), old_end)
                )
            continue

        if _is_overlaps_end(new_start, new_end, old_start, old_end):
            if old_price == new_price:
                instance.start_date = old_start
                instance.end_date = max(new_end, old_end) if new_end else old_end
            else:
                price_adjustments.append(
                    _prepare_price_segment(product_id, old_price, old_start, new_start - timedelta(days=1))
                )
    with transaction.atomic():
        overlapping_prices.delete()
        if price_adjustments:
            Price.objects.bulk_create(price_adjustments)
        if price_histories:
            PriceChangeHistory.objects.bulk_create(price_histories)


def _prepare_price_segment(product_id: int, amount: int, start: date, end: date | None) -> Price:
    return Price(product_id=product_id, amount=amount, start_date=start, end_date=end)


def _prepare_price_history_segment(
    product_id: int, old_amount: int, new_amount: int, start: date, end: date | None
) -> PriceChangeHistory:
    return PriceChangeHistory(
        product_id=product_id, old_amount=old_amount, new_amount=new_amount, start_date=start, end_date=end
    )


def _is_fully_overwritten(new_start: date, new_end: date | None, old_start: date, old_end: date | None) -> bool:
    return new_start <= old_start and (new_end is None or (old_end is not None and new_end >= old_end))


def _is_fully_inside(new_start: date, new_end: date | None, old_start: date, old_end: date | None) -> bool:
    return old_start < new_start and (old_end is None or (new_end is not None and new_end < old_end))


def _is_overlaps_start(new_start: date, new_end: date | None, old_start: date, old_end: date | None) -> bool:
    return new_start <= old_start and (new_end is not None and (old_end is None or new_end < old_end))


def _is_overlaps_end(new_start: date, new_end: date | None, old_start: date, old_end: date | None) -> bool:
    if new_end is None:
        return old_start < new_start
    return old_start < new_start and (old_end is None or new_end >= old_end)
