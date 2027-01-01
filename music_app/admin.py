from django.contrib import admin
from .models import Donemmynaija_Album, Donemmynaija_Genre, Donemmynaija_Track


@admin.register(Donemmynaija_Genre)
class Donemmynaija_GenreAdmin(admin.ModelAdmin):
    list_display = ("Donemmynaija_name", "Donemmynaija_slug")
    prepopulated_fields = {"Donemmynaija_slug": ("Donemmynaija_name",)}


@admin.register(Donemmynaija_Album)
class Donemmynaija_AlbumAdmin(admin.ModelAdmin):
    list_display = ("Donemmynaija_title", "Donemmynaija_artist", "Donemmynaija_created_at")


@admin.register(Donemmynaija_Track)
class Donemmynaija_TrackAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_title",
        "Donemmynaija_artist",
        "Donemmynaija_genre",
        "Donemmynaija_plays",
        "Donemmynaija_verified",
    )
    list_filter = ("Donemmynaija_genre", "Donemmynaija_verified", "Donemmynaija_is_trending")
    search_fields = ("Donemmynaija_title", "Donemmynaija_artist")