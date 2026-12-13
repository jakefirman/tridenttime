import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, Post

MEDIA = tempfile.mkdtemp()


def make_image(size=(3000, 2000), fmt="PNG", name="photo.png"):
    buf = BytesIO()
    Image.new("RGB", size, (12, 44, 86)).save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=f"image/{fmt.lower()}")


@override_settings(MEDIA_ROOT=MEDIA)
class BlogTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_superuser("ed", "ed@example.com", "pw")
        self.cat = Category.objects.create(name="Game Recaps", slug="game-recaps")

    def post(self, title, days_ago=0, **kw):
        kw.setdefault("status", Post.Status.PUBLISHED)
        return Post.objects.create(
            title=title, body="<p>Hello Mariners fans.</p>", author=self.user,
            published_at=timezone.now() - timedelta(days=days_ago), **kw,
        )

    def test_slug_is_generated_and_unique(self):
        a = self.post("Big Win")
        b = self.post("Big Win")
        self.assertEqual(a.slug, "big-win")
        self.assertEqual(b.slug, "big-win-2")

    def test_home_features_latest_and_lists_rest(self):
        old = self.post("Older one", days_ago=3)
        new = self.post("Newest one", days_ago=1)
        resp = self.client.get(reverse("blog:home"))
        self.assertEqual(resp.context["featured"], new)
        self.assertEqual(list(resp.context["page"].object_list), [old])

    def test_drafts_and_scheduled_posts_are_hidden(self):
        draft = self.post("Draft", status=Post.Status.DRAFT)
        future = self.post("Future", days_ago=-2)
        resp = self.client.get(reverse("blog:home"))
        self.assertIsNone(resp.context["featured"])
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(future.get_absolute_url()).status_code, 404)
        self.client.force_login(self.user)
        resp = self.client.get(draft.get_absolute_url())
        self.assertContains(resp, "Preview")

    def test_uploaded_image_is_resized_and_thumbnailed(self):
        p = self.post("Photo post", image=make_image())
        with Image.open(p.image.path) as img:
            self.assertLessEqual(max(img.size), 2000)
            self.assertEqual(img.format, "JPEG")
        with Image.open(p.thumbnail.path) as thumb:
            self.assertEqual(thumb.size, (800, 500))

    def test_pages_render(self):
        p = self.post("Recap", category=self.cat)
        for url in [
            reverse("blog:home"), p.get_absolute_url(), self.cat.get_absolute_url(),
            reverse("blog:search") + "?q=recap", reverse("blog:feed"), "/sitemap.xml",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_admin_add_post_with_image(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("admin:blog_post_add")).status_code, 200)
        now = timezone.localtime()
        resp = self.client.post(reverse("admin:blog_post_add"), {
            "title": "From the admin", "slug": "from-the-admin", "subtitle": "",
            "category": self.cat.pk, "image": make_image(name="hero.png"), "image_caption": "",
            "body": "<p>Body</p>", "status": "published",
            "published_at_0": now.strftime("%Y-%m-%d"), "published_at_1": now.strftime("%H:%M:%S"),
            "author": self.user.pk,
        })
        self.assertEqual(resp.status_code, 302, getattr(resp, "context", None) and resp.context["adminform"].form.errors)
        post = Post.objects.get(slug="from-the-admin")
        self.assertTrue(post.thumbnail)
