from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django_summernote.admin import SummernoteModelAdmin

from .models import Category, Post

admin.site.site_header = "Trident Time"
admin.site.site_title = "Trident Time admin"
admin.site.index_title = "Write, edit and publish"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "post_count")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    @admin.display(description="Posts")
    def post_count(self, obj):
        return obj.posts.count()


@admin.register(Post)
class PostAdmin(SummernoteModelAdmin):
    summernote_fields = ("body",)

    class Media:
        css = {"all": ("css/admin.css",)}

    list_display = ("thumb", "title", "status_badge", "category", "published_at", "author")
    list_display_links = ("thumb", "title")
    list_filter = ("status", "category", "published_at")
    search_fields = ("title", "subtitle", "body")
    date_hierarchy = "published_at"
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("image_preview", "view_on_site_link")
    actions = ("make_published", "make_draft")
    save_on_top = True
    list_per_page = 25

    fieldsets = (
        (None, {"fields": ("title", "subtitle", "category")}),
        ("Featured image", {"fields": ("image", "image_preview", "image_caption")}),
        (None, {"fields": ("body",)}),
        ("Publishing", {"fields": ("status", "published_at", "view_on_site_link")}),
        ("Advanced", {"classes": ("collapse",), "fields": ("slug", "author")}),
    )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault("author", request.user.pk)
        return initial

    def save_model(self, request, obj, form, change):
        if not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    @admin.display(description="")
    def thumb(self, obj):
        if obj.card_image_url:
            return format_html(
                '<img src="{}" style="width:72px;height:45px;object-fit:cover;border-radius:4px">',
                obj.card_image_url,
            )
        return "—"

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj):
        live = obj.status == Post.Status.PUBLISHED
        if live and obj.published_at > timezone.now():
            color, label = "#b7791f", "Scheduled"
        elif live:
            color, label = "#005C5C", "Published"
        else:
            color, label = "#6b7280", "Draft"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:10px;'
            'font-size:11px;font-weight:600">{}</span>',
            color,
            label,
        )

    @admin.display(description="Current image")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width:420px;max-height:260px;border-radius:6px">',
                obj.image.url,
            )
        return "No image yet."

    @admin.display(description="Link")
    def view_on_site_link(self, obj):
        if obj.pk:
            return format_html('<a href="{}" target="_blank">View post ↗</a>', obj.get_absolute_url())
        return "Save the post to get its link."

    @admin.action(description="Publish selected posts")
    def make_published(self, request, queryset):
        n = queryset.update(status=Post.Status.PUBLISHED)
        self.message_user(request, f"{n} post(s) published.", messages.SUCCESS)

    @admin.action(description="Move selected posts back to draft")
    def make_draft(self, request, queryset):
        n = queryset.update(status=Post.Status.DRAFT)
        self.message_user(request, f"{n} post(s) moved to draft.", messages.SUCCESS)
