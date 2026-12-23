from django.test import TestCase
from django.urls import reverse

from .models import Category, Product


class StoreFlowTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Elektronika', slug='elektronika')
        self.product = Product.objects.create(
            category=self.category,
            name='Test phone',
            price=100000,
            old_price=120000,
            rating=4.8,
            reviews='10',
        )

    def test_home_lists_active_product(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test phone')

    def test_add_to_cart_and_checkout(self):
        response = self.client.post(
            reverse('add_to_cart', args=[self.product.pk]),
            {'quantity': 2, 'next': reverse('cart')},
        )
        self.assertRedirects(response, reverse('cart'))

        response = self.client.get(reverse('cart'))
        self.assertContains(response, '200000 so\'m')

        response = self.client.post(reverse('checkout'), {
            'full_name': 'Test User',
            'phone': '+998901234567',
            'address': 'Toshkent',
            'payment': 'cash',
        })
        self.assertEqual(response.status_code, 302)

    def test_phone_registration_and_login(self):
        response = self.client.post(reverse('register'), {
            'full_name': 'Telefon User',
            'phone': '+998901112233',
            'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('home'))

        self.client.get(reverse('logout'))
        response = self.client.post(reverse('login'), {
            'phone': '+998901112233',
            'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('home'))

    def test_invalid_registration_does_not_raise_server_error(self):
        response = self.client.post(reverse('register'), {
            'full_name': 'Telefon User',
            'phone': '+998901112233',
            'password': '123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Parol kamida 6 ta belgidan')

    def test_invalid_login_does_not_raise_server_error(self):
        response = self.client.post(reverse('login'), {
            'phone': '+998901112233',
            'password': 'wrong-password',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Telefon raqam yoki parol noto‘g‘ri')

# Create your tests here.
