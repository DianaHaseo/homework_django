from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from catalog.forms import ProductForm
from catalog.models import Category, Contact, Product
from catalog.services import get_products_by_category


User = get_user_model()


class CategoryModelTest(TestCase):
    """Тестирование модели категорий."""

    def test_category_str(self):
        category = Category.objects.create(
            name="Телеграм-боты",
            description="Боты для автоматизации задач",
        )

        self.assertEqual(str(category), "Телеграм-боты")


class ProductModelTest(TestCase):
    """Тестирование модели продуктов."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="StrongPass!2026",
        )

        self.category = Category.objects.create(
            name="Программы",
            description="Полезные программы",
        )

        self.product = Product.objects.create(
            name="Тестовый продукт",
            description="Описание продукта",
            category=self.category,
            price="1000.00",
            owner=self.user,
        )

    def test_product_str(self):
        self.assertEqual(
            str(self.product),
            "Тестовый продукт",
        )

    def test_product_is_not_published_by_default(self):
        self.assertFalse(self.product.is_published)

    def test_product_has_owner(self):
        self.assertEqual(self.product.owner, self.user)


class ProductFormTest(TestCase):
    """Тестирование формы продукта."""

    def setUp(self):
        self.category = Category.objects.create(
            name="Программы",
        )

    def get_form_data(self, **kwargs):
        data = {
            "name": "Полезная программа",
            "description": "Описание программы",
            "category": self.category.pk,
            "price": "1500.00",
        }
        data.update(kwargs)
        return data

    def test_valid_product_form(self):
        form = ProductForm(
            data=self.get_form_data(),
        )

        self.assertTrue(form.is_valid())

    def test_product_name_with_forbidden_word(self):
        form = ProductForm(
            data=self.get_form_data(
                name="Бесплатно",
            ),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_product_description_with_forbidden_word(self):
        form = ProductForm(
            data=self.get_form_data(
                description="Это обман",
            ),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("description", form.errors)

    def test_negative_product_price(self):
        form = ProductForm(
            data=self.get_form_data(
                price="-100.00",
            ),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)


class ProductViewsTest(TestCase):
    """Тестирование представлений продуктов."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="StrongPass!2026",
        )

        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="StrongPass!2026",
        )

        self.category = Category.objects.create(
            name="Программы",
        )

        self.published_product = Product.objects.create(
            name="Опубликованный продукт",
            description="Описание",
            category=self.category,
            price="1000.00",
            owner=self.user,
            is_published=True,
        )

        self.unpublished_product = Product.objects.create(
            name="Неопубликованный продукт",
            description="Описание",
            category=self.category,
            price="2000.00",
            owner=self.user,
        )

    def test_anonymous_user_sees_only_published_products(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Опубликованный продукт",
        )
        self.assertNotContains(
            response,
            "Неопубликованный продукт",
        )

    def test_owner_sees_own_unpublished_products(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("home"))

        self.assertContains(
            response,
            "Неопубликованный продукт",
        )

    def test_anonymous_user_cannot_open_product_detail(self):
        response = self.client.get(
            reverse(
                "product_detail",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertRedirects(
            response,
            f"{reverse('login')}?next="
            f"{reverse('product_detail', kwargs={'pk': self.published_product.pk})}",
            fetch_redirect_response=False,
        )

    def test_owner_can_open_own_unpublished_product(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "product_detail",
                kwargs={"pk": self.unpublished_product.pk},
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_open_unpublished_product(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse(
                "product_detail",
                kwargs={"pk": self.unpublished_product.pk},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_cannot_create_product(self):
        response = self.client.get(
            reverse("product_create"),
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            reverse("login"),
            response.url,
        )

    def test_authenticated_user_can_create_product(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse("product_create"),
            {
                "name": "Новый продукт",
                "description": "Описание нового продукта",
                "category": self.category.pk,
                "price": "3000.00",
            },
        )

        self.assertEqual(response.status_code, 302)

        product = Product.objects.get(
            name="Новый продукт",
        )

        self.assertEqual(product.owner, self.other_user)
        self.assertFalse(product.is_published)

    def test_owner_can_update_product(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "product_update",
                kwargs={"pk": self.published_product.pk},
            ),
            {
                "name": "Изменённое название",
                "description": "Новое описание",
                "category": self.category.pk,
                "price": "1500.00",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.published_product.refresh_from_db()

        self.assertEqual(
            self.published_product.name,
            "Изменённое название",
        )

    def test_other_user_cannot_update_product(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse(
                "product_update",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

        self.published_product.refresh_from_db()

        self.assertEqual(
            self.published_product.name,
            "Опубликованный продукт",
        )

    def test_owner_can_delete_product(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "product_delete",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse("home"),
        )

        self.assertFalse(
            Product.objects.filter(
                pk=self.published_product.pk,
            ).exists()
        )

    def test_other_user_cannot_delete_product(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                "product_delete",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Product.objects.filter(
                pk=self.published_product.pk,
            ).exists()
        )

    def test_moderator_sees_all_products(self):
        permission = Permission.objects.get(
            content_type__app_label="catalog",
            codename="can_unpublish_product",
        )

        moderator = User.objects.create_user(
            email="moderator@example.com",
            password="StrongPass!2026",
        )
        moderator.user_permissions.add(permission)

        self.client.force_login(moderator)

        response = self.client.get(reverse("home"))

        self.assertContains(
            response,
            "Неопубликованный продукт",
        )

    def test_moderator_can_unpublish_product(self):
        permission = Permission.objects.get(
            content_type__app_label="catalog",
            codename="can_unpublish_product",
        )

        moderator = User.objects.create_user(
            email="moderator@example.com",
            password="StrongPass!2026",
        )
        moderator.user_permissions.add(permission)

        self.client.force_login(moderator)

        response = self.client.post(
            reverse(
                "product_unpublish",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse(
                "product_detail",
                kwargs={"pk": self.published_product.pk},
            ),
        )

        self.published_product.refresh_from_db()

        self.assertFalse(
            self.published_product.is_published,
        )

    def test_user_without_permission_cannot_unpublish_product(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                "product_unpublish",
                kwargs={"pk": self.published_product.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

        self.published_product.refresh_from_db()

        self.assertTrue(
            self.published_product.is_published,
        )


class ContactViewTest(TestCase):
    """Тестирование страницы контактов."""

    def setUp(self):
        self.contact = Contact.objects.create(
            country="Россия",
            tax_number="1234567890",
            address="Москва",
        )

    def test_contact_page(self):
        response = self.client.get(
            reverse("contacts"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["contact"],
            self.contact,
        )

    def test_contact_form_success(self):
        response = self.client.post(
            reverse("contacts"),
            {
                "name": "Иван",
                "phone": "+79990000000",
                "message": "Тестовое обращение",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["result"],
            "Спасибо! Ваше обращение успешно принято.",
        )

    def test_contact_form_with_empty_fields(self):
        response = self.client.post(
            reverse("contacts"),
            {
                "name": "",
                "phone": "",
                "message": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["result"],
            "Заполните все поля формы.",
        )


class ProductCategoryCacheTest(TestCase):
    """Тестирование кеширования товаров по категориям."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="cache_owner@example.com",
            password="StrongPass!2026",
        )

        self.category = Category.objects.create(
            name="Программы",
        )

        self.other_category = Category.objects.create(
            name="Боты",
        )

        self.product = Product.objects.create(
            name="Тестовый продукт",
            description="Описание продукта",
            category=self.category,
            price="1000.00",
            owner=self.user,
            is_published=True,
        )

        self.category_cache_key = (
            f"category_{self.category.pk}"
        )
        self.other_category_cache_key = (
            f"category_{self.other_category.pk}"
        )

        cache.delete(self.category_cache_key)
        cache.delete(self.other_category_cache_key)

    def tearDown(self):
        cache.delete(self.category_cache_key)
        cache.delete(self.other_category_cache_key)

    def test_products_are_cached_by_category(self):
        products = get_products_by_category(
            self.category.pk
        )

        self.assertEqual(
            [product.pk for product in products],
            [self.product.pk],
        )

        self.assertEqual(
            cache.get(self.category_cache_key),
            products,
        )

    def test_cached_products_are_reused(self):
        get_products_by_category(self.category.pk)

        with self.assertNumQueries(0):
            products = get_products_by_category(
                self.category.pk
            )

        self.assertEqual(
            [product.pk for product in products],
            [self.product.pk],
        )

    def test_cache_is_invalidated_after_product_creation(self):
        get_products_by_category(self.category.pk)

        self.assertIsNotNone(
            cache.get(self.category_cache_key)
        )

        self.client.force_login(self.user)

        response = self.client.post(
            reverse("product_create"),
            {
                "name": "Новый продукт",
                "description": "Описание нового продукта",
                "category": self.category.pk,
                "price": "2000.00",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(
            cache.get(self.category_cache_key)
        )

    def test_cache_is_invalidated_after_product_update(self):
        get_products_by_category(self.category.pk)
        get_products_by_category(self.other_category.pk)

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "product_update",
                kwargs={"pk": self.product.pk},
            ),
            {
                "name": "Изменённый продукт",
                "description": "Новое описание",
                "category": self.other_category.pk,
                "price": "1500.00",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(
            cache.get(self.category_cache_key)
        )
        self.assertIsNone(
            cache.get(self.other_category_cache_key)
        )

    def test_cache_is_invalidated_after_product_deletion(self):
        get_products_by_category(self.category.pk)

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "product_delete",
                kwargs={"pk": self.product.pk},
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(
            cache.get(self.category_cache_key)
        )

    def test_cache_is_invalidated_after_unpublishing(self):
        get_products_by_category(self.category.pk)

        permission = Permission.objects.get(
            content_type__app_label="catalog",
            codename="can_unpublish_product",
        )

        moderator = User.objects.create_user(
            email="cache_moderator@example.com",
            password="StrongPass!2026",
        )
        moderator.user_permissions.add(permission)

        self.client.force_login(moderator)

        response = self.client.post(
            reverse(
                "product_unpublish",
                kwargs={"pk": self.product.pk},
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(
            cache.get(self.category_cache_key)
        )