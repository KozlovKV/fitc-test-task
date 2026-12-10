from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Назначить активного пользователя модератором чеков.'

    def add_arguments(self, parser):
        parser.add_argument('username')

    @transaction.atomic
    def handle(self, *args, username, **options):
        user = (
            get_user_model()
            .objects.select_for_update()
            .filter(username=username, is_active=True)
            .first()
        )
        if user is None:
            raise CommandError('Активный пользователь с таким именем не найден.')

        permissions = list(
            Permission.objects.filter(
                content_type__app_label='receipts',
                content_type__model='receipt',
                codename__in=['view_receipt', 'change_receipt'],
            )
        )
        if len(permissions) != 2:
            raise CommandError('Сначала примените миграции.')
        group, _ = Group.objects.get_or_create(name='Модераторы чеков')
        group.permissions.add(*permissions)
        user.groups.add(group)
        user.is_staff = True
        user.save(update_fields=['is_staff'])
        self.stdout.write(f'{username} может модерировать чеки.')
