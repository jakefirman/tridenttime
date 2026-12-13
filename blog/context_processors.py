from django.db.models import Count, Q
from django.utils import timezone

from .models import Category, Post


def site(request):
    categories = (
        Category.objects.annotate(
            live=Count(
                "posts",
                filter=Q(posts__status=Post.Status.PUBLISHED, posts__published_at__lte=timezone.now()),
            )
        )
        .filter(live__gt=0)
        .order_by("name")
    )
    return {
        "SITE_NAME": "Trident Time",
        "SITE_TAGLINE": "Mariners talk from the cheap seats",
        "nav_categories": categories,
    }
