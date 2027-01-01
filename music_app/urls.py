from django.urls import path
from . import views

urlpatterns = [
    path("", views.Donemmynaija_discover_view, name="Donemmynaija_discover"),
    path("album/<int:album_id>/", views.Donemmynaija_album_detail_view, name="Donemmynaija_album_detail"),
    path("upload/", views.Donemmynaija_upload_view, name="Donemmynaija_upload"),
    path("profile/", views.Donemmynaija_profile_view, name="Donemmynaija_profile"),
    path("profile/<str:username>/", views.Donemmynaija_profile_view, name="Donemmynaija_profile_user"),
    path("follow/<str:username>/", views.Donemmynaija_toggle_follow_view, name="Donemmynaija_toggle_follow"),
    path("dashboard/", views.Donemmynaija_artist_dashboard_view, name="Donemmynaija_artist_dashboard"),
    path("service/", views.Donemmynaija_service_view, name="Donemmynaija_service"),
    path("signup/", views.Donemmynaija_signup_view, name="Donemmynaija_signup"),
    path("signin/", views.Donemmynaija_signin_view, name="Donemmynaija_signin"),
    path("signout/", views.Donemmynaija_signout_view, name="Donemmynaija_signout"),
    path("api/artists/", views.Donemmynaija_artist_lookup_view, name="Donemmynaija_artists"),
    path("api/play/<int:track_id>/", views.Donemmynaija_increment_play_view, name="Donemmynaija_play"),
]