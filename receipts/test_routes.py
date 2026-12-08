from django.test import TestCase
from django.urls import reverse


class RouteTests(TestCase):
    def test_account_workflow(self):
        for route in ['receipts:list', 'receipts:new']:
            url = reverse(route)
            self.assertRedirects(self.client.get(url), f'/accounts/login/?next={url}')
        password = 'example-test-password2026'
        self.assertRedirects(
            self.client.post(
                reverse('register'),
                {
                    'username': 'buyer',
                    'password1': password,
                    'password2': password,
                },
            ),
            reverse('login'),
        )
        self.assertRedirects(
            self.client.post(
                reverse('login'), {'username': 'buyer', 'password': password}
            ),
            reverse('receipts:list'),
        )
        for route in ['receipts:list', 'receipts:new']:
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
