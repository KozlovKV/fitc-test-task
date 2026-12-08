from django.contrib.auth import get_user_model
from django.db import DataError, IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from .models import Receipt, ReceiptStatus


class ReceiptModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('buyer')
        self.fields = {
            'owner': self.user,
            'fn': '001',
            'fd': '2',
            'fp': '3',
            'amount': 1000,
            'purchased_at': timezone.now(),
            'purchase_timezone': 'Europe/Moscow',
        }

    def test_default_and_winner(self):
        receipt = Receipt.objects.create(**self.fields)
        self.assertEqual(receipt.status, ReceiptStatus.PENDING)
        Receipt.objects.filter(pk=receipt.pk).update(status=ReceiptStatus.WON)
        receipt.refresh_from_db()
        self.assertEqual(receipt.get_status_display(), 'Вы выиграли')

    def test_global_identity(self):
        Receipt.objects.create(**self.fields)
        other = get_user_model().objects.create_user('other')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Receipt.objects.create(**{**self.fields, 'owner': other})

    def test_database_constraints(self):
        for changes, error in [
            ({'amount': 999}, IntegrityError),
            ({'status': 'rejected'}, IntegrityError),
            ({'status': 'unknown'}, DataError),
        ]:
            with (
                self.subTest(changes=changes),
                self.assertRaises(error),
                transaction.atomic(),
            ):
                Receipt.objects.create(**{**self.fields, **changes})
