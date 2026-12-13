from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .models import Category, Post

PER_PAGE = 9


def _posts():
    return Post.published.select_related("author", "category")


def home(request):
    posts = _posts()
    page_number = request.GET.get("page") or 1

    # The newest post is the big headline; everything else goes in the grid.
    page = Paginator(posts[1:], PER_PAGE).get_page(page_number)
    featured = posts.first() if page.number == 1 else None
    return render(request, "blog/home.html", {"featured": featured, "page": page})


def post_detail(request, slug):
    post = get_object_or_404(Post.objects.select_related("author", "category"), slug=slug)
    is_live = Post.published.filter(pk=post.pk).exists()
    if not is_live and not request.user.is_staff:
        raise Http404
    related = _posts().exclude(pk=post.pk)
    if post.category_id:
        related = related.filter(category_id=post.category_id)
    return render(
        request,
        "blog/post_detail.html",
        {"post": post, "is_preview": not is_live, "related": related[:3]},
    )


def category(request, slug):
    cat = get_object_or_404(Category, slug=slug)
    page = Paginator(_posts().filter(category=cat), PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "blog/post_list.html", {"heading": cat.name, "page": page})


def search(request):
    q = request.GET.get("q", "").strip()
    posts = _posts().none()
    if q:
        posts = _posts().filter(Q(title__icontains=q) | Q(subtitle__icontains=q) | Q(body__icontains=q))
    page = Paginator(posts, PER_PAGE).get_page(request.GET.get("page"))
    return render(
        request,
        "blog/post_list.html",
        {"heading": f"Search: “{q}”" if q else "Search", "page": page, "query": q},
    )
