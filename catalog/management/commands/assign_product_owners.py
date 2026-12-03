from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Product


class Command(BaseCommand):
    help = "Назначает указанного пользователя владельцем продуктов без владельца"

    def add_arguments(self, parser):
        parser.add_argument(
            "email",
            type=str,
            help="Электронная почта пользователя",
        )

    def handle(self, *args, **options):
        email = options["email"].strip()

        User = get_user_model()

        try:
            owner = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise CommandError(
                "Пользователь с указанной электронной почтой не найден."
            )
        except User.MultipleObjectsReturned:
            raise CommandError(
                "Найдено несколько пользователей с таким адресом."
            )

        products = Product.objects.filter(owner__isnull=True)
        count = products.count()

        products.update(owner=owner)

        self.stdout.write(
            self.style.SUCCESS(
                f"Пользователь {owner.email} назначен владельцем "
                f"для продуктов: {count}."
            )
        )
