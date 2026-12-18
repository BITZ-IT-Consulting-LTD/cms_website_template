import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from users.models import User


def picture(fmt='PNG', name='photo.png'):
    data = io.BytesIO()
    Image.new('RGB', (4, 4), 'red').save(data, fmt)
    return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ContentImageUploadTests(APITestCase):
    url = '/api/posts/content-images/'

    def setUp(self):
        self.admin = User.objects.create_superuser('boss', 'boss@example.com', 'pw-for-tests-1')

    def test_needs_permission(self):
        self.assertEqual(self.client.post(self.url, {'image': picture()}).status_code, 401)
        self.client.force_authenticate(User.objects.create_user('nobody', 'n@example.com', 'pw-for-tests-1'))
        self.assertEqual(self.client.post(self.url, {'image': picture()}).status_code, 403)

    def test_stores_picture_under_its_real_type(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.url, {'image': picture('PNG', 'photo.gif')})
        self.assertEqual(response.status_code, 201, response.data)
        self.assertRegex(response.data['url'], r'/posts/content/\d{4}/\d{2}/[0-9a-f]{32}\.png$')

    def test_refuses_other_files(self):
        self.client.force_authenticate(self.admin)
        fake = SimpleUploadedFile('photo.png', b'<script>alert(1)</script>', content_type='image/png')
        self.assertEqual(self.client.post(self.url, {'image': fake}).status_code, 400)
        self.assertEqual(self.client.post(self.url, {'image': picture('BMP', 'photo.bmp')}).status_code, 400)
