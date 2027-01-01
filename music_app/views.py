from urllib.parse import urlencode
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.db.models import F, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from .models import (
    Donemmynaija_Album,
    Donemmynaija_Genre,
    Donemmynaija_Profile,
    Donemmynaija_Track,
)


def Donemmynaija_signup_view(request):
    if request.user.is_authenticated:
        return redirect("Donemmynaija_discover")

    Donemmynaija_next = request.GET.get("next") or request.POST.get("next") or ""
    Donemmynaija_form = UserCreationForm(request.POST or None)

    if request.method == "POST":
        if Donemmynaija_form.is_valid():
            Donemmynaija_user = Donemmynaija_form.save()
            login(request, Donemmynaija_user)
            messages.success(request, "Account created. Welcome to Donemmynaija Music.")
            return redirect(Donemmynaija_next or "Donemmynaija_discover")
        messages.error(request, "Please fix the sign-up errors below.")

    return render(
        request,
        "music_app/Donemmynaija_signup.html",
        {
            "Donemmynaija_form": Donemmynaija_form,
            "Donemmynaija_next": Donemmynaija_next,
            "Donemmynaija_active_section": "discover",
        },
    )


def Donemmynaija_signin_view(request):
    if request.user.is_authenticated:
        return redirect("Donemmynaija_discover")

    Donemmynaija_next = request.GET.get("next") or request.POST.get("next") or ""
    Donemmynaija_error = None

    if request.method == "POST":
        Donemmynaija_username = request.POST.get("username", "").strip()
        Donemmynaija_password = request.POST.get("password", "")
        Donemmynaija_user = authenticate(
            request,
            username=Donemmynaija_username,
            password=Donemmynaija_password,
        )
        if Donemmynaija_user is not None:
            login(request, Donemmynaija_user)
            messages.success(request, f"Signed in as @{Donemmynaija_user.username}.")
            return redirect(Donemmynaija_next or "Donemmynaija_discover")
        Donemmynaija_error = "Invalid username or password."

    return render(
        request,
        "music_app/Donemmynaija_signin.html",
        {
            "Donemmynaija_error": Donemmynaija_error,
            "Donemmynaija_next": Donemmynaija_next,
            "Donemmynaija_active_section": "discover",
        },
    )


@require_POST
def Donemmynaija_signout_view(request):
    logout(request)
    messages.success(request, "You have been signed out.")
    return redirect("Donemmynaija_discover")


def Donemmynaija_discover_view(request):
    Donemmynaija_query = request.GET.get("q", "").strip()
    Donemmynaija_genre_slug = request.GET.get("genre", "").strip()
    Donemmynaija_section = request.GET.get("section", "discover").strip()

    Donemmynaija_genres = Donemmynaija_Genre.objects.all()
    Donemmynaija_tracks = (
        Donemmynaija_Track.objects.select_related("Donemmynaija_genre", "Donemmynaija_album")
        .prefetch_related("Donemmynaija_featured_users")
    )

    if Donemmynaija_genre_slug and Donemmynaija_genre_slug != "all":
        Donemmynaija_tracks = Donemmynaija_tracks.filter(
            Donemmynaija_genre__Donemmynaija_slug=Donemmynaija_genre_slug
        )

    if Donemmynaija_query:
        Donemmynaija_tracks = Donemmynaija_tracks.filter(
            Q(Donemmynaija_title__icontains=Donemmynaija_query)
            | Q(Donemmynaija_artist__icontains=Donemmynaija_query)
            | Q(Donemmynaija_featured_raw__icontains=Donemmynaija_query)
            | Q(Donemmynaija_featured_users__username__icontains=Donemmynaija_query)
            | Q(Donemmynaija_album__Donemmynaija_title__icontains=Donemmynaija_query)
        ).distinct()

    if Donemmynaija_section == "charts":
        Donemmynaija_tracks = Donemmynaija_tracks.order_by("-Donemmynaija_plays")

    Donemmynaija_albums = Donemmynaija_Album.objects.all()[:8]

    context = {
        "Donemmynaija_genres": Donemmynaija_genres,
        "Donemmynaija_tracks": Donemmynaija_tracks[:24],
        "Donemmynaija_albums": Donemmynaija_albums,
        "Donemmynaija_query": Donemmynaija_query,
        "Donemmynaija_active_genre": Donemmynaija_genre_slug or "all",
        "Donemmynaija_active_section": Donemmynaija_section,
        "Donemmynaija_auth_required": request.GET.get("auth_required") == "1",
        "Donemmynaija_next": request.GET.get("next", ""),
    }
    return render(request, "music_app/Donemmynaija_discover.html", context)


def Donemmynaija_upload_view(request):
    if not request.user.is_authenticated:
        messages.info(request, "Please sign in or create an account to upload tracks.")
        query = urlencode({"auth_required": "1", "next": reverse("Donemmynaija_upload")})
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    Donemmynaija_genres = Donemmynaija_Genre.objects.all()
    Donemmynaija_profile, _ = Donemmynaija_Profile.objects.get_or_create(
        Donemmynaija_user=request.user
    )

    if request.method == "POST":
        upload_type = request.POST.get("upload_type", "song").strip()
        if upload_type not in {"song", "album", "non_musical"}:
            upload_type = "song"

        title = request.POST.get("title", "").strip()
        artist = request.POST.get("artist", "").strip()
        featured_raw = request.POST.get("featured_artists", "").strip()
        genre_id = request.POST.get("genre")
        album_title = request.POST.get("album_title", "").strip()
        cover = request.FILES.get("cover")
        audio = request.FILES.get("audio")

        if upload_type == "song" and not featured_raw:
            messages.error(
                request,
                "Single tracks require the Featuring field (add 1 or more featured artists, or 'None').",
            )
        elif not title or not artist or not audio:
            messages.error(request, "Title, artist/creator name, and audio file are required.")
        else:
            genre = (
                Donemmynaija_Genre.objects.filter(pk=genre_id).first()
                if genre_id
                else None
            )
            album_obj = None
            if upload_type == "album":
                album_obj = Donemmynaija_Album.objects.create(
                    Donemmynaija_uploader=request.user,
                    Donemmynaija_title=album_title or title,
                    Donemmynaija_artist=artist,
                    Donemmynaija_cover=cover,
                )

            cleaned_featured = (
                "" if featured_raw.lower() in {"none", "n/a", "-"} else featured_raw
            )

            track = Donemmynaija_Track.objects.create(
                Donemmynaija_uploader=request.user,
                Donemmynaija_upload_type=upload_type,
                Donemmynaija_title=title,
                Donemmynaija_artist=artist,
                Donemmynaija_featured_raw=cleaned_featured,
                Donemmynaija_genre=genre,
                Donemmynaija_album=album_obj,
                Donemmynaija_cover=cover,
                Donemmynaija_audio=audio,
            )
            track.Donemmynaija_sync_featured_tags()
            messages.success(request, "Your upload is now live on Donemmynaija Music.")
            return redirect("Donemmynaija_artist_dashboard")

    return render(
        request,
        "music_app/Donemmynaija_upload.html",
        {
            "Donemmynaija_genres": Donemmynaija_genres,
            "Donemmynaija_default_artist": Donemmynaija_profile.Donemmynaija_display_name,
            "Donemmynaija_active_section": "upload",
        },
    )


def Donemmynaija_profile_view(request):
    if not request.user.is_authenticated:
        query = urlencode({"auth_required": "1", "next": reverse("Donemmynaija_profile")})
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    Donemmynaija_profile, _ = Donemmynaija_Profile.objects.get_or_create(
        Donemmynaija_user=request.user
    )

    if request.method == "POST":
        Donemmynaija_profile.Donemmynaija_stage_name = request.POST.get(
            "stage_name", ""
        ).strip()
        Donemmynaija_profile.Donemmynaija_bio = request.POST.get("bio", "").strip()
        if request.FILES.get("avatar"):
            Donemmynaija_profile.Donemmynaija_avatar = request.FILES["avatar"]
        Donemmynaija_profile.save()
        messages.success(request, "Profile updated.")
        return redirect("Donemmynaija_profile")

    return render(
        request,
        "music_app/Donemmynaija_profile.html",
        {
            "Donemmynaija_profile": Donemmynaija_profile,
            "Donemmynaija_active_section": "profile",
        },
    )


def Donemmynaija_artist_dashboard_view(request):
    if not request.user.is_authenticated:
        query = urlencode(
            {"auth_required": "1", "next": reverse("Donemmynaija_artist_dashboard")}
        )
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    Donemmynaija_tracks = Donemmynaija_Track.objects.filter(
        Donemmynaija_uploader=request.user
    ).select_related("Donemmynaija_genre")
    Donemmynaija_albums = Donemmynaija_Album.objects.filter(
        Donemmynaija_uploader=request.user
    )
    Donemmynaija_total_plays = (
        Donemmynaija_tracks.aggregate(total=Sum("Donemmynaija_plays"))["total"] or 0
    )

    return render(
        request,
        "music_app/Donemmynaija_artist_dashboard.html",
        {
            "Donemmynaija_tracks": Donemmynaija_tracks,
            "Donemmynaija_albums": Donemmynaija_albums,
            "Donemmynaija_total_plays": Donemmynaija_total_plays,
            "Donemmynaija_active_section": "dashboard",
        },
    )


def Donemmynaija_service_view(request):
    return render(
        request,
        "music_app/Donemmynaija_service.html",
        {"Donemmynaija_active_section": "service"},
    )


@require_GET
def Donemmynaija_artist_lookup_view(request):
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse({"artists": []})
    User = get_user_model()
    matches = User.objects.filter(
        Q(username__icontains=q)
        | Q(first_name__icontains=q)
        | Q(last_name__icontains=q)
        | Q(Donemmynaija_profile__Donemmynaija_stage_name__icontains=q)
    ).select_related("Donemmynaija_profile")[:8]
    data = [
        {
            "username": u.username,
            "display_name": (
                u.Donemmynaija_profile.Donemmynaija_stage_name.strip()
                if hasattr(u, "Donemmynaija_profile")
                and u.Donemmynaija_profile.Donemmynaija_stage_name.strip()
                else (f"{u.first_name} {u.last_name}".strip() or u.username)
            ),
        }
        for u in matches
    ]
    return JsonResponse({"artists": data})


@require_POST
def Donemmynaija_increment_play_view(request, track_id):
    track = get_object_or_404(Donemmynaija_Track, pk=track_id)
    Donemmynaija_Track.objects.filter(pk=track.pk).update(
        Donemmynaija_plays=F("Donemmynaija_plays") + 1
    )
    track.refresh_from_db()
    return JsonResponse({"Donemmynaija_plays": track.Donemmynaija_plays})