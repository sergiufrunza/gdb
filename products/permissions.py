from rest_framework import permissions


class IsProductOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.created_by_id == request.user.id


class IsWishListOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id


class IsProductPriceOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        product = view.get_product()
        return product.created_by_id == request.user.id

    def has_object_permission(self, request, view, obj):
        return obj.product.created_by_id == request.user.id
