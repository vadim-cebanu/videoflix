
from django.contrib import admin
from django.utils.html import format_html
from .models import Movie

@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "thumbnail_preview", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "description")
    readonly_fields = ("status",)
    
    def thumbnail_preview(self, obj):
        if obj.thumbnail:
            return format_html('<img src="{}" style="height:40px;" />', obj.thumbnail.url)
        return "-"
    thumbnail_preview.short_description = "Preview"