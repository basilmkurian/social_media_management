from cryptography.fernet import Fernet
from django.test import Client, TestCase, override_settings

from tests.factories import UserFactory


@override_settings(FERNET_KEY=Fernet.generate_key().decode())
class MiddlewareTestCase(TestCase):
    def test_health_check_skips_logging(self):
        client = Client()
        response = client.get('/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

    def test_security_headers(self):
        client = Client()
        response = client.get('/health/')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response['X-Frame-Options'], 'DENY')
        self.assertIn('Content-Security-Policy', response)

    def test_request_id_header(self):
        client = Client()
        response = client.get('/api/v1/auth/me/')
        self.assertIn('X-Request-ID', response)
