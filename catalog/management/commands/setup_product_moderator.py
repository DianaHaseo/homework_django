from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from catalog.models import Product


class Command(BaseCommand):
    help = "Создаёт группу модераторов продуктов и назначает разрешения"

    def handle(self, *args, **options):
        content_type = ContentType.objects.get_for_model(Product)

        permissions = Permission.objects.filter(
            content_type=content_type,
            codename__in=[
                "can_unpublish_product",
                "delete_product",
            ],
        )

        if permissions.count() != 2:
            self.stderr.write(
                self.style.ERROR(
                    "Не найдены необходимые разрешения. "
                    "Сначала выполните миграции."
                )
            )
            return

        group, created = Group.objects.get_or_create(
            name="Модератор продуктов"
        )

        group.permissions.set(permissions)

        if created:
            self.stdout.write(
                self.style.SUCCESS(
                    "Группа «Модератор продуктов» создана."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Группа «Модератор продуктов» обновлена."
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Назначены права: отмена публикации и удаление продуктов."
            )
        )