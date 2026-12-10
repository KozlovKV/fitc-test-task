from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Receipt


class HistorySortingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.buyer = get_user_model().objects.create_user('buyer')
        other = get_user_model().objects.create_user('other')
        today = timezone.now()
        for index in range(13):
            Receipt.objects.create(
                owner=other if index == 12 else cls.buyer,
                fn=str(index),
                fd='2',
                fp='3',
                amount=10000 if index in (0, 12) else 1000,
                purchased_at=today - timedelta(days=index),
                purchase_timezone='Europe/Moscow',
                status='won' if index == 1 else 'pending',
            )

    def setUp(self):
        self.client.force_login(self.buyer)
        self.url = reverse('receipts:list')

    def test_sort_before_pagination(self):
        for column, first in [
            ('amount', '0'),
            ('purchased_at', '0'),
            ('status', '1'),
            ('registered_at', '11'),
        ]:
            with self.subTest(column=column):
                params = {'sort': column, 'direction': 'desc'}
                response = self.client.get(self.url, params)
                page = response.context['page']
                self.assertEqual(page.results[0].fn, first)
                self.assertEqual(page.count, 12)
                self.assertContains(response, 'aria-sort="descending"')
                self.assertContains(
                    response, f'sort={column}&amp;direction=desc&amp;page=2'
                )
                second = self.client.get(self.url, {**params, 'page': 2}).context[
                    'page'
                ]
                self.assertCountEqual(
                    [item.fn for item in page.results + second.results],
                    [str(index) for index in range(12)],
                )

    def test_ascending_sort_and_ties(self):
        response = self.client.get(self.url, {'sort': 'amount', 'direction': 'asc'})
        self.assertEqual(
            [r.fn for r in response.context['page'].results],
            [str(i) for i in range(1, 11)],
        )
        self.assertContains(response, 'aria-sort="ascending"')
        self.assertContains(response, 'href="?sort=amount&amp;direction=desc"')

    def test_unknown_sort(self):
        for params in ({'sort': 'owner'}, {'direction': 'wrong'}):
            self.assertEqual(self.client.get(self.url, params).status_code, 404)
