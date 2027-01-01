from django.contrib import admin
from .models import (
    Donemmynaija_Album,
    Donemmynaija_Follow,
    Donemmynaija_Genre,
    Donemmynaija_MonetizationApplication,
    Donemmynaija_Playlist,
    Donemmynaija_Profile,
    Donemmynaija_ReservedHandle,
    Donemmynaija_Track,
    Donemmynaija_TrackComment,
    Donemmynaija_TrackLike,
)


@admin.register(Donemmynaija_Genre)
class Donemmynaija_GenreAdmin(admin.ModelAdmin):
    list_display = ("Donemmynaija_name", "Donemmynaija_slug")
    search_fields = ("Donemmynaija_name",)
    prepopulated_fields = {"Donemmynaija_slug": ("Donemmynaija_name",)}


@admin.register(Donemmynaija_ReservedHandle)
class Donemmynaija_ReservedHandleAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_handle",
        "Donemmynaija_owner_user",
        "Donemmynaija_reason",
        "Donemmynaija_is_active",
        "Donemmynaija_created_at",
    )
    search_fields = ("Donemmynaija_handle",)
    list_filter = ("Donemmynaija_is_active",)


@admin.register(Donemmynaija_Profile)
class Donemmynaija_ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_username",
        "Donemmynaija_display_name",
        "Donemmynaija_verification_tier",
        "Donemmynaija_monetization_enabled",
        "Donemmynaija_followers_count",
        "Donemmynaija_total_plays",
        "Donemmynaija_failed_attempts",
        "Donemmynaija_blocked_until",
    )
    search_fields = (
        "Donemmynaija_username",
        "Donemmynaija_display_name",
        "Donemmynaija_email",
    )
    list_filter = (
        "Donemmynaija_is_blue_verified",
        "Donemmynaija_monetization_enabled",
        "Donemmynaija_monetization_status",
    )


@admin.register(Donemmynaija_Album)
class Donemmynaija_AlbumAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_title",
        "Donemmynaija_artist",
        "Donemmynaija_release_type",
        "Donemmynaija_genre",
    )
    search_fields = (
        "Donemmynaija_title",
        "Donemmynaija_artist__Donemmynaija_username",
    )


@admin.register(Donemmynaija_Track)
class Donemmynaija_TrackAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_title",
        "Donemmynaija_artist",
        "Donemmynaija_genre",
        "Donemmynaija_plays",
        "Donemmynaija_is_published",
    )
    search_fields = (
        "Donemmynaija_title",
        "Donemmynaija_artist__Donemmynaija_username",
    )
    list_filter = ("Donemmynaija_genre", "Donemmynaija_is_published")


@admin.register(Donemmynaija_MonetizationApplication)
class Donemmynaija_MonetizationApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "Donemmynaija_artist",
        "Donemmynaija_status",
        "Donemmynaija_songs_snapshot",
        "Donemmynaija_followers_snapshot",
        "Donemmynaija_plays_snapshot",
        "Donemmynaija_created_at",
    )
    list_filter = ("Donemmynaija_status",)


admin.site.register(Donemmynaija_Follow)
admin.site.register(Donemmynaija_TrackLike)
admin.site.register(Donemmynaija_TrackComment)
admin.site.register(Donemmynaija_Playlist)