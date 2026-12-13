from django.contrib.sitemaps import Sitemap
from django.contrib.syndication.views import Feed
from django.urls import reverse_lazy

from .models import Post


class LatestPostsFeed(Feed):
    title = "Trident Time"
    link = reverse_lazy("blog:home")
    description = "A Seattle Mariners blog."

    def items(self):
        return Post.published.all()[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_pubdate(self, item):
        return item.published_at


class PostSitemap(Sitemap):
    changefreq = "weekly"

    def items(self):
        return Post.published.all()

    def lastmod(self, obj):
        return obj.updated_at
