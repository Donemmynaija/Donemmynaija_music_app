from django.urls import path

from . import views

urlpatterns = [
    path("", views.Donemmynaija_discover_view, name="Donemmynaija_discover"),
    path("artist/<str:username>/", views.Donemmynaija_artist_profile_view, name="Donemmynaija_artist_profile"),
    path("album/<int:album_id>/", views.Donemmynaija_album_detail_view, name="Donemmynaija_album_detail"),
    path("signin/", views.Donemmynaija_signin_view, name="Donemmynaija_signin"),
    path("signup/", views.Donemmynaija_signup_view, name="Donemmynaija_signup"),
    path("signout/", views.Donemmynaija_signout_view, name="Donemmynaija_signout"),
    path("profile/", views.Donemmynaija_profile_view, name="Donemmynaija_profile"),
    path("profile/edit/", views.Donemmynaija_edit_profile_view, name="Donemmynaija_edit_profile"),
    path("dashboard/", views.Donemmynaija_artist_dashboard_view, name="Donemmynaija_artist_dashboard"),
    path("upload/", views.Donemmynaija_upload_view, name="Donemmynaija_upload"),
    path("service/", views.Donemmynaija_service_view, name="Donemmynaija_service"),
    path("follow/<str:username>/", views.Donemmynaija_toggle_follow_view, name="Donemmynaija_toggle_follow"),
    path("toggle-like/<int:track_id>/", views.Donemmynaija_toggle_like_view, name="Donemmynaija_toggle_like"),
    path("comment/<int:track_id>/", views.Donemmynaija_add_comment_view, name="Donemmynaija_add_comment"),
    path("api/artists/", views.Donemmynaija_api_artists_view, name="Donemmynaija_api_artists"),
    path("api/search/", views.Donemmynaija_api_search_view, name="Donemmynaija_api_search"),
    path("api/notifications/", views.Donemmynaija_api_notifications_view, name="Donemmynaija_api_notifications"),
    path("api/notifications/read/", views.Donemmynaija_api_notifications_read_view, name="Donemmynaija_api_notifications_read"),
    path("api/play/<int:track_id>/", views.Donemmynaija_api_play_view, name="Donemmynaija_api_play"),
]