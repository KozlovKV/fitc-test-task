from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Receipt


class ApiTests(TestCase):
    def test_contract_and_ownership(self):
        url = reverse('receipts-api')
        spec = self.client.get(reverse('openapi')).json()
        responses = spec['paths'][url]['get']['responses']
        self.assertIn('401', responses)
        self.assertEqual(self.client.get(url).status_code, 401)
        buyer = get_user_model().objects.create_user('buyer')
        other = get_user_model().objects.create_user('other')
        for i in range(12):
            Receipt.objects.create(
                owner=other if i == 11 else buyer,
                fn=str(i),
                fd='2',
                fp='3',
                amount=1000,
                purchased_at=timezone.now(),
                purchase_timezone='Europe/Moscow',
                status='won',
            )
        self.client.force_login(buyer)
        data = self.client.get(url, {'user_id': other.pk}).json()
        self.assertEqual(
            set(data),
            set(responses['200']['content']['application/json']['schema']['required']),
        )
        self.assertEqual(data['count'], 11)
        self.assertEqual(len(data['results']), 10)
        self.assertEqual(data['results'][0]['fn'], '10')
        self.assertEqual(data['results'][0]['status'], 'won')
        self.assertEqual(
            set(data['results'][0]),
            set(spec['components']['schemas']['ReceiptInfo']['required']),
        )
        self.assertEqual(self.client.get(data['next']).json()['results'][0]['fn'], '0')
        self.assertContains(
            self.client.get(reverse('receipts:list'), {'page': 2}), '2 / 2'
        )
        self.assertEqual(self.client.get(url, {'page': 'bad'}).status_code, 404)
