from django.core.cache import cache

from catalog.models import Product


CACHE_TTL = 60 * 15


def get_products_by_category(category_id):
    """
    Возвращает товары выбранной категории с использованием кеша Redis.
    """
    cache_key = f"category_{category_id}"

    products = cache.get(cache_key)

    if products is None:
        products = list(
            Product.objects
            .filter(category_id=category_id)
            .select_related("category", "owner")
            .order_by("id")
        )

        cache.set(
            cache_key,
            products,
            timeout=CACHE_TTL,
        )

    return products


def invalidate_products_by_category_cache(category_id):
    """
    Удаляет кеш товаров выбранной категории.
    """
    cache.delete(f"category_{category_id}")