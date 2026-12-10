from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from .models import Receipt
from .services import ReceiptError, ReceiptInput, register_receipt

MSK = ZoneInfo('Europe/Moscow')
PERIOD = override_settings(
    PROMO_START=datetime(2026, 12, 1, tzinfo=MSK),
    PROMO_END=datetime(2026, 12, 10, tzinfo=MSK),
)
FIELDS = {
    'fn': '001',
    'fd': '2',
    'fp': '3',
    'amount': '1000.00',
    'purchased_at': '2026-12-10T03:59',
    'purchase_timezone': 'Asia/Novosibirsk',
}


@PERIOD
class WorkflowTests(TestCase):
    def setUp(self):
        self.buyer = get_user_model().objects.create_user('buyer')
        self.client.force_login(self.buyer)

    def send(self, **fields):
        return self.client.post(reverse('receipts:new'), {**FIELDS, **fields})

    def test_create_and_list(self):
        self.assertEqual(
            self.send(status='won', owner='999').json()['status'], 'pending'
        )
        self.assertContains(
            self.client.get(reverse('receipts:list')), '10.12.2026 03:59'
        )
        self.assertEqual(self.send().status_code, 409)
        receipt = Receipt.objects.get()
        self.assertEqual(receipt.owner, self.buyer)
        receipt.status, receipt.rejection_reason = 'rejected', 'Ошибка в чеке'
        receipt.save()
        self.assertEqual(self.send().status_code, 409)

    def test_period_and_formats(self):
        for field, value in [
            ('purchased_at', '2026-12-10T04:00'),
            ('amount', '999.99'),
            ('amount', '1000.123'),
            ('fp', 'abc'),
            ('purchase_timezone', 'Bad/Zone'),
        ]:
            with self.subTest(field=field, value=value):
                self.assertIn(field, self.send(**{field: value}).json()['errors'])
        self.assertEqual(self.send(purchased_at='2026-12-01T04:00').status_code, 201)

    def test_dst(self):
        for moment in ('2026-03-29T02:30', '2026-10-25T02:30'):
            response = self.send(purchased_at=moment, purchase_timezone='Europe/Berlin')
            self.assertIn('перевода часов', response.json()['errors']['purchased_at'])

    def test_manual_moderation(self):
        self.send()
        receipt = Receipt.objects.get()
        url = reverse('admin:receipts_receipt_change', args=[receipt.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        moderator = get_user_model().objects.create_user('moderator')
        for _ in range(2):
            call_command('grant_receipt_moderator', moderator.username)
        moderator.refresh_from_db()
        self.assertTrue(moderator.is_staff)
        self.assertEqual(
            moderator.get_all_permissions(),
            {
                'receipts.view_receipt',
                'receipts.change_receipt',
            },
        )
        cabinet = reverse('receipts:list')
        moderation = reverse('admin:receipts_receipt_changelist')
        self.assertNotContains(self.client.get(cabinet), moderation)
        self.client.force_login(moderator)
        self.assertContains(self.client.get(cabinet), moderation)
        self.assertEqual(self.client.get(moderation).status_code, 200)
        self.assertContains(
            self.client.post(url, {'status': 'rejected', 'rejection_reason': ' '}),
            'Укажите причину',
        )
        self.assertEqual(
            self.client.post(
                url, {'status': 'won', 'rejection_reason': ''}
            ).status_code,
            302,
        )
        receipt.refresh_from_db()
        self.assertEqual(receipt.status, 'won')
        self.client.force_login(self.buyer)
        self.assertContains(self.client.get(reverse('receipts:list')), 'Вы выиграли')

    def test_inactive_moderator(self):
        user = get_user_model().objects.create_user('inactive', is_active=False)
        with self.assertRaises(CommandError):
            call_command('grant_receipt_moderator', user.username)
        user.refresh_from_db()
        self.assertFalse(user.is_staff)


@PERIOD
class ConcurrentRegistrationTests(TransactionTestCase):
    def test_simultaneous_duplicate(self):
        buyer = get_user_model().objects.create_user('buyer')
        barrier = Barrier(2)

        def submit():
            try:
                barrier.wait(timeout=10)
                register_receipt(buyer, ReceiptInput(**FIELDS))
                return 'created'
            except ReceiptError as exc:
                return exc.field
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            self.assertCountEqual(
                [future.result(timeout=15) for future in futures], ['created', 'form']
            )
        self.assertEqual(Receipt.objects.count(), 1)
