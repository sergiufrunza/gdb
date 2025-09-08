from rest_framework_nested import routers

from .views import PriceViewSet, ProductViewSet, WishListViewSet

router = routers.SimpleRouter()
router.register(r"products", ProductViewSet, basename="products")
router.register(r"wishlists", WishListViewSet, basename="wishlists")
products_router = routers.NestedSimpleRouter(router, r"products", lookup="product")
products_router.register(r"prices", PriceViewSet, basename="product-prices")

urlpatterns = router.urls + products_router.urls
