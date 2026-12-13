from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import Truncator, slugify
from PIL import Image, ImageOps

HERO_MAX = (2000, 2000)
THUMB_SIZE = (800, 500)  # 16:10 crop for the post cards


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("blog:category", args=[self.slug])


class PublishedManager(models.Manager):
    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(status=Post.Status.PUBLISHED, published_at__lte=timezone.now())
        )


def hero_upload_to(instance, filename):
    return f"posts/{timezone.now():%Y/%m}/{filename}"


def thumb_upload_to(instance, filename):
    return f"posts/thumbs/{timezone.now():%Y/%m}/{filename}"


class Post(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=220,
        unique=True,
        help_text="The post's web address. Filled in from the title automatically.",
    )
    subtitle = models.CharField(
        max_length=300,
        blank=True,
        help_text="Optional one-line teaser shown under the headline.",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="posts"
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="posts"
    )
    image = models.ImageField(
        "featured image",
        upload_to=hero_upload_to,
        blank=True,
        help_text="The big picture at the top of the post and on the home page. "
        "Wide (landscape) photos look best. Large photos are shrunk automatically.",
    )
    image_caption = models.CharField(max_length=250, blank=True)
    thumbnail = models.ImageField(upload_to=thumb_upload_to, blank=True, editable=False)
    body = models.TextField(
        help_text="Write your post. Use the picture button (or drag a photo in) to add images."
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(
        "publish date",
        default=timezone.now,
        help_text="Set a future date to schedule the post.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    published = PublishedManager()

    class Meta:
        ordering = ["-published_at"]
        indexes = [models.Index(fields=["status", "-published_at"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blog:post_detail", args=[self.slug])

    @property
    def excerpt(self):
        if self.subtitle:
            return self.subtitle
        return Truncator(strip_tags(self.body)).words(30, truncate="…")

    @property
    def reading_minutes(self):
        return max(1, round(len(strip_tags(self.body).split()) / 225))

    @property
    def card_image_url(self):
        if self.thumbnail:
            return self.thumbnail.url
        if self.image:
            return self.image.url
        return ""

    def _unique_slug(self):
        base = slugify(self.title)[:200] or "post"
        slug, n = base, 2
        while Post.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f"{base}-{n}"
            n += 1
        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()

        image_changed = False
        if self.image:
            old = None
            if self.pk:
                old = Post.objects.filter(pk=self.pk).values_list("image", flat=True).first()
            image_changed = old != self.image.name or not self.thumbnail

        if image_changed and not getattr(self.image, "_committed", True):
            self._shrink_hero()

        super().save(*args, **kwargs)

        if image_changed:
            self._make_thumbnail()
            super().save(update_fields=["thumbnail"])
        elif not self.image and self.thumbnail:
            self.thumbnail.delete(save=False)
            super().save(update_fields=["thumbnail"])

    # --- image helpers -------------------------------------------------

    @staticmethod
    def _to_jpeg(img, size=None, crop=False, quality=85):
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                background.paste(img, mask=img.split()[-1])
            else:
                background.paste(img.convert("RGB"))
            img = background
        if crop:
            img = ImageOps.fit(img, size, Image.LANCZOS, centering=(0.5, 0.4))
        elif size:
            img.thumbnail(size, Image.LANCZOS)
        buf = BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        return buf.getvalue()

    def _shrink_hero(self):
        """Resize a freshly uploaded photo so pages stay fast on phones."""
        try:
            self.image.seek(0)
            with Image.open(self.image) as img:
                data = self._to_jpeg(img, HERO_MAX)
        except (OSError, ValueError):
            return  # leave unusual files alone
        name = Path(self.image.name).stem + ".jpg"
        self.image = ContentFile(data, name=name)

    def _make_thumbnail(self):
        try:
            with self.image.open("rb") as f, Image.open(f) as img:
                data = self._to_jpeg(img, THUMB_SIZE, crop=True, quality=80)
        except (OSError, ValueError, FileNotFoundError):
            return
        if self.thumbnail:
            self.thumbnail.delete(save=False)
        name = Path(self.image.name).stem + "-thumb.jpg"
        self.thumbnail.save(name, ContentFile(data), save=False)
