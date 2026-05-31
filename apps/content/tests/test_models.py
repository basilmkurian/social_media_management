from cryptography.fernet import Fernet
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.accounts.models import Platform
from apps.content.models import Post
from services import content_service
from tests.factories import PostFactory, UserFactory


@override_settings(FERNET_KEY=Fernet.generate_key().decode())
class PostModelTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)

    def test_can_transition_to(self):
        post = PostFactory(user=self.user, status='draft')
        self.assertTrue(post.can_transition_to('review'))
        self.assertFalse(post.can_transition_to('published'))

    def test_transition_post_status(self):
        post = PostFactory(user=self.user, status='draft')
        content_service.transition_post_status(post, 'review')
        post.refresh_from_db()
        self.assertEqual(post.status, 'review')

    def test_invalid_transition(self):
        post = PostFactory(user=self.user, status='published')
        with self.assertRaises(ValidationError):
            content_service.transition_post_status(post, 'draft')

    def test_validate_variant_content(self):
        with self.assertRaises(ValidationError):
            content_service.validate_variant_content('twitter', 'x' * 281)

    def test_add_variant(self):
        post = PostFactory(user=self.user)
        variant = content_service.add_variant(post, 'twitter', 'Hello Twitter!')
        self.assertEqual(variant.content, 'Hello Twitter!')
        self.assertEqual(variant.character_count, 14)
