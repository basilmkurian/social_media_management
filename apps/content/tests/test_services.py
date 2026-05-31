from datetime import timedelta
from io import BytesIO
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from apps.accounts.models import Platform
from apps.content.models import PostMedia
from core.exceptions import ScheduleConflictError
from services import content_service, schedule_service
from tests.factories import PlatformAccountFactory, PostFactory, PostVariantFactory, UserFactory


@override_settings(FERNET_KEY=Fernet.generate_key().decode())
class ContentServiceTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.post = PostFactory(user=self.user)

    def test_update_post(self):
        updated = content_service.update_post(self.post, title='New Title')
        self.assertEqual(updated.title, 'New Title')

    def test_soft_delete_post(self):
        content_service.soft_delete_post(self.post)
        self.post.refresh_from_db()
        self.assertTrue(self.post.is_deleted)

    def test_upload_media_image(self):
        image = Image.new('RGB', (100, 100), color='red')
        buffer = BytesIO()
        image.save(buffer, format='JPEG')
        buffer.seek(0)
        file = SimpleUploadedFile('test.jpg', buffer.read(), content_type='image/jpeg')
        media = content_service.upload_media(self.post, file, alt_text='test image')
        self.assertEqual(media.media_type, PostMedia.MediaType.IMAGE)

    def test_remove_media(self):
        image = Image.new('RGB', (50, 50), color='blue')
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        file = SimpleUploadedFile('test.png', buffer.read(), content_type='image/png')
        media = content_service.upload_media(self.post, file)
        content_service.remove_media(media)
        self.assertFalse(PostMedia.objects.filter(id=media.id).exists())


@override_settings(FERNET_KEY=Fernet.generate_key().decode(), CELERY_TASK_ALWAYS_EAGER=True)
class ScheduleServiceTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.variant = PostVariantFactory(post__user=self.user, platform=self.platform)

    def test_create_schedule_past_raises(self):
        with self.assertRaises(ValidationError):
            schedule_service.create_schedule(
                self.variant, self.account, timezone.now() - timedelta(hours=1)
            )

    @patch('services.schedule_service.dispatch_post.apply_async')
    @patch('config.celery.app.control.revoke')
    def test_cancel_schedule(self, mock_revoke, mock_apply):
        mock_apply.return_value = MagicMock(id='task-1')
        schedule = schedule_service.create_schedule(
            self.variant, self.account, timezone.now() + timedelta(hours=2)
        )
        schedule_service.cancel_schedule(schedule)
        schedule.refresh_from_db()
        self.assertEqual(schedule.status, 'cancelled')
        mock_revoke.assert_called_once()

    @patch('services.schedule_service.dispatch_post.apply_async')
    def test_get_calendar_view(self, mock_apply):
        mock_apply.return_value = MagicMock(id='task-1')
        scheduled_at = timezone.now() + timedelta(days=1)
        schedule_service.create_schedule(self.variant, self.account, scheduled_at)
        start = timezone.now().date()
        end = (timezone.now() + timedelta(days=7)).date()
        calendar = schedule_service.get_calendar_view(self.user, start, end)
        self.assertTrue(len(calendar) >= 1)
