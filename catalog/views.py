from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin,
)
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from catalog.forms import ProductForm
from catalog.models import Category, Contact, Product
from catalog.services import (
    get_products_by_category,
    invalidate_products_by_category_cache,
)


def is_product_moderator(user):
    return (
        user.is_authenticated
        and user.has_perm("catalog.can_unpublish_product")
    )


def can_delete_any_product(user):
    return (
        is_product_moderator(user)
        and user.has_perm("catalog.delete_product")
    )


class ProductListView(ListView):
    model = Product
    template_name = "home.html"
    context_object_name = "products"
    paginate_by = 6
    ordering = "id"

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if is_product_moderator(user):
            return queryset

        if user.is_authenticated:
            return queryset.filter(
                Q(is_published=True) | Q(owner=user)
            ).distinct()

        return queryset.filter(is_published=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.order_by("name")
        return context


class CategoryProductsView(ListView):
    template_name = "category_products.html"
    context_object_name = "products"

    def get_queryset(self):
        self.category = get_object_or_404(
            Category,
            pk=self.kwargs["category_id"],
        )

        products = get_products_by_category(self.category.pk)
        user = self.request.user

        if is_product_moderator(user):
            return products

        if user.is_authenticated:
            return [
                product
                for product in products
                if product.is_published or product.owner_id == user.pk
            ]

        return [
            product
            for product in products
            if product.is_published
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["category"] = self.category
        return context


@method_decorator(cache_page(60 * 15), name="dispatch")
@method_decorator(vary_on_cookie, name="dispatch")
class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = "product_detail.html"
    context_object_name = "product"

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if is_product_moderator(user):
            return queryset

        return queryset.filter(
            Q(is_published=True) | Q(owner=user)
        ).distinct()


class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "product_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        form.instance.is_published = False

        messages.success(
            self.request,
            "Продукт добавлен и ожидает публикации.",
        )

        response = super().form_valid(form)

        invalidate_products_by_category_cache(
            self.object.category_id
        )

        return response

    def get_success_url(self):
        return reverse(
            "product_detail",
            kwargs={"pk": self.object.pk},
        )


class ProductUpdateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    UpdateView,
):
    model = Product
    form_class = ProductForm
    template_name = "product_form.html"
    context_object_name = "product"

    def test_func(self):
        product = self.get_object()
        user = self.request.user

        return (
            product.owner_id == user.pk
            or is_product_moderator(user)
        )

    def form_valid(self, form):
        old_category_id = Product.objects.filter(
            pk=self.object.pk
        ).values_list(
            "category_id",
            flat=True,
        ).get()

        response = super().form_valid(form)

        new_category_id = self.object.category_id

        invalidate_products_by_category_cache(old_category_id)

        if new_category_id != old_category_id:
            invalidate_products_by_category_cache(new_category_id)

        return response

    def get_success_url(self):
        return reverse(
            "product_detail",
            kwargs={"pk": self.object.pk},
        )


class ProductDeleteView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    DeleteView,
):
    model = Product
    template_name = "product_confirm_delete.html"
    context_object_name = "product"
    success_url = reverse_lazy("home")

    def test_func(self):
        product = self.get_object()
        user = self.request.user

        return (
            product.owner_id == user.pk
            or can_delete_any_product(user)
        )

    def form_valid(self, form):
        category_id = self.object.category_id

        response = super().form_valid(form)

        invalidate_products_by_category_cache(category_id)

        return response


class ProductUnpublishView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    View,
):
    permission_required = "catalog.can_unpublish_product"
    raise_exception = True

    def post(self, request, *args, **kwargs):
        product = get_object_or_404(
            Product,
            pk=kwargs["pk"],
        )

        if product.is_published:
            product.is_published = False
            product.save(
                update_fields=["is_published", "updated_at"]
            )

            invalidate_products_by_category_cache(
                product.category_id
            )

            messages.success(
                request,
                "Публикация продукта отменена.",
            )

        return redirect(
            "product_detail",
            pk=product.pk,
        )


class ContactView(TemplateView):
    template_name = "contacts.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["contact"] = Contact.objects.order_by("id").first()
        return context

    def post(self, request, *args, **kwargs):
        name = request.POST.get("name", "").strip()
        phone = request.POST.get("phone", "").strip()
        message = request.POST.get("message", "").strip()

        if name and phone and message:
            result = "Спасибо! Ваше обращение успешно принято."
        else:
            result = "Заполните все поля формы."

        context = self.get_context_data()
        context["result"] = result

        return render(
            request,
            self.template_name,
            context,
        )