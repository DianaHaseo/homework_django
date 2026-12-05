from django.contrib import admin

from catalog.models import Category, Contact, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "price",
        "category",
        "owner",
        "is_published",
    )
    list_filter = (
        "category",
        "is_published",
    )
    search_fields = (
        "name",
        "description",
    )
    list_editable = ("is_published",)


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "country",
        "tax_number",
        "address",
    )
