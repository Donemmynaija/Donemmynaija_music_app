from urllib.parse import urlencode
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.db.models import F, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from .emails import (
    Donemmynaija_send_album_upload_email,
    Donemmynaija_send_follower_email,
    Donemmynaija_send_signin_email,
    Donemmynaija_send_track_upload_email,
    Donemmynaija_send_welcome_email,
)
from .models import (
    Donemmynaija_Album,
    Donemmynaija_Genre,
    Donemmynaija_Profile,
    Donemmynaija_Track,
)


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def Donemmynaija_signup_view(request):
    if request.user.is_authenticated:
        return redirect("Donemmynaija_discover")

    Donemmynaija_next = request.GET.get("next") or request.POST.get("next") or ""
    Donemmynaija_form = UserCreationForm(request.POST or None)
    email_input = (request.POST.get("email") or "").strip()

    if request.method == "POST":
        if not email_input:
            messages.error(request, "Please enter your email or Gmail address for notifications.")
        elif Donemmynaija_form.is_valid():
            Donemmynaija_user = Donemmynaija_form.save(commit=False)
            Donemmynaija_user.email = email_input
            Donemmynaija_user.save()
            profile, _ = Donemmynaija_Profile.objects.get_or_create(
                Donemmynaija_user=Donemmynaija_user
            )
            profile.Donemmynaija_email = email_input
            profile.save(update_fields=["Donemmynaija_email"])

            login(request, Donemmynaija_user)
            Donemmynaija_send_welcome_email(Donemmynaija_user)
            messages.success(
                request,
                f"Account created. Welcome email sent to {email_input}.",
            )
            return redirect(Donemmynaija_next or "Donemmynaija_discover")
        else:
            messages.error(request, "Please fix the sign-up errors below.")

    return render(
        request,
        "music_app/Donemmynaija_signup.html",
        {
            "Donemmynaija_form": Donemmynaija_form,
            "Donemmynaija_email": email_input,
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
            Donemmynaija_send_signin_email(Donemmynaija_user, _client_ip(request))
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
        Donemmynaija_Track.objects.select_related(
            "Donemmynaija_genre", "Donemmynaija_album", "Donemmynaija_uploader"
        )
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
            | Q(Donemmynaija_produced_by__icontains=Donemmynaija_query)
            | Q(Donemmynaija_featured_raw__icontains=Donemmynaija_query)
            | Q(Donemmynaija_featured_users__username__icontains=Donemmynaija_query)
            | Q(Donemmynaija_album__Donemmynaija_title__icontains=Donemmynaija_query)
        ).distinct()

    if Donemmynaija_section == "charts":
        Donemmynaija_tracks = Donemmynaija_tracks.order_by("-Donemmynaija_plays")

    Donemmynaija_albums = (
        Donemmynaija_Album.objects.select_related("Donemmynaija_genre")
        .prefetch_related("tracks")[:12]
    )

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


def Donemmynaija_album_detail_view(request, album_id):
    album = get_object_or_404(
        Donemmynaija_Album.objects.select_related("Donemmynaija_genre"),
        pk=album_id,
    )
    album.Donemmynaija_refresh_featured_summary()
    tracks = album.tracks.prefetch_related("Donemmynaija_featured_users").order_by(
        "Donemmynaija_track_number", "id"
    )
    return render(
        request,
        "music_app/Donemmynaija_album_detail.html",
        {
            "Donemmynaija_album": album,
            "Donemmynaija_tracks": tracks,
            "Donemmynaija_active_section": "discover",
        },
    )


def Donemmynaija_upload_view(request):
    if not request.user.is_authenticated:
        messages.info(request, "Please sign in or create an account to upload tracks.")
        query = urlencode({"auth_required": "1", "next": reverse("Donemmynaija_upload")})
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    Donemmynaija_genres = Donemmynaija_Genre.objects.all()
    Donemmynaija_profile, _ = Donemmynaija_Profile.objects.get_or_create(
        Donemmynaija_user=request.user
    )
    existing_tracks = Donemmynaija_Track.objects.filter(
        Donemmynaija_uploader=request.user
    ).order_by("-Donemmynaija_created_at")[:50]

    if request.method == "POST":
        upload_type = request.POST.get("upload_type", "song").strip()
        if upload_type not in {"song", "album", "non_musical"}:
            upload_type = "song"

        artist = request.POST.get("artist", "").strip()
        genre_id = request.POST.get("genre")
        genre = (
            Donemmynaija_Genre.objects.filter(pk=genre_id).first()
            if genre_id
            else None
        )

        if upload_type == "album":
            album_title = request.POST.get("album_title", "").strip()
            album_cover = request.FILES.get("album_cover")
            existing_ids = [
                int(x) for x in request.POST.getlist("existing_track_ids") if x.isdigit()
            ]
            track_titles = request.POST.getlist("ep_track_title")
            track_features = request.POST.getlist("ep_track_featured")
            track_producers = request.POST.getlist("ep_track_producer")
            track_covers = request.FILES.getlist("ep_track_cover")
            track_audios = request.FILES.getlist("ep_track_audio")

            new_track_rows = []
            for idx, audio_file in enumerate(track_audios):
                t_title = (track_titles[idx] if idx < len(track_titles) else "").strip()
                if t_title or audio_file:
                    new_track_rows.append(
                        (
                            t_title or f"Track {idx + 1}",
                            (track_features[idx] if idx < len(track_features) else "").strip(),
                            (track_producers[idx] if idx < len(track_producers) else "").strip(),
                            track_covers[idx] if idx < len(track_covers) else None,
                            audio_file,
                        )
                    )

            total_tracks = len(existing_ids) + len(new_track_rows)
            if not album_title or not artist:
                messages.error(request, "EP/Album title and primary artist name are required.")
            elif total_tracks < 2:
                messages.error(request, "An EP/Album must contain at least 2 tracks.")
            else:
                album_obj = Donemmynaija_Album.objects.create(
                    Donemmynaija_uploader=request.user,
                    Donemmynaija_title=album_title,
                    Donemmynaija_artist=artist,
                    Donemmynaija_genre=genre,
                    Donemmynaija_cover=album_cover,
                )

                track_num = 1
                for t_title, t_feat, t_prod, t_cover, t_audio in new_track_rows:
                    cleaned_feat = "" if t_feat.lower() in {"none", "n/a", "-"} else t_feat
                    track = Donemmynaija_Track.objects.create(
                        Donemmynaija_uploader=request.user,
                        Donemmynaija_upload_type="album",
                        Donemmynaija_title=t_title,
                        Donemmynaija_artist=artist,
                        Donemmynaija_produced_by=t_prod,
                        Donemmynaija_track_number=track_num,
                        Donemmynaija_featured_raw=cleaned_feat,
                        Donemmynaija_genre=genre,
                        Donemmynaija_album=album_obj,
                        Donemmynaija_cover=t_cover,
                        Donemmynaija_audio=t_audio,
                    )
                    track.Donemmynaija_sync_featured_tags(notify_users=True)
                    track_num += 1

                for existing_track in Donemmynaija_Track.objects.filter(
                    Donemmynaija_uploader=request.user,
                    pk__in=existing_ids,
                ):
                    existing_track.Donemmynaija_album = album_obj
                    existing_track.Donemmynaija_upload_type = "album"
                    existing_track.Donemmynaija_track_number = track_num
                    if not existing_track.Donemmynaija_genre and genre:
                        existing_track.Donemmynaija_genre = genre
                    existing_track.save(
                        update_fields=[
                            "Donemmynaija_album",
                            "Donemmynaija_upload_type",
                            "Donemmynaija_track_number",
                            "Donemmynaija_genre",
                        ]
                    )
                    existing_track.Donemmynaija_sync_featured_tags(notify_users=False)
                    track_num += 1

                album_obj.Donemmynaija_refresh_featured_summary()
                Donemmynaija_send_album_upload_email(album_obj, track_num - 1)
                messages.success(
                    request,
                    f"Published '{album_obj.Donemmynaija_title}' with {track_num - 1} tracks.",
                )
                return redirect("Donemmynaija_album_detail", album_id=album_obj.pk)

        else:
            title = request.POST.get("title", "").strip()
            produced_by = request.POST.get("produced_by", "").strip()
            featured_raw = request.POST.get("featured_artists", "").strip()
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
                cleaned_featured = (
                    "" if featured_raw.lower() in {"none", "n/a", "-"} else featured_raw
                )
                track = Donemmynaija_Track.objects.create(
                    Donemmynaija_uploader=request.user,
                    Donemmynaija_upload_type=upload_type,
                    Donemmynaija_title=title,
                    Donemmynaija_artist=artist,
                    Donemmynaija_produced_by=produced_by,
                    Donemmynaija_featured_raw=cleaned_featured,
                    Donemmynaija_genre=genre,
                    Donemmynaija_cover=cover,
                    Donemmynaija_audio=audio,
                )
                track.Donemmynaija_sync_featured_tags(notify_users=True)
                Donemmynaija_send_track_upload_email(track)
                messages.success(request, "Your upload is now live on Donemmynaija Music.")
                return redirect("Donemmynaija_artist_dashboard")

    return render(
        request,
        "music_app/Donemmynaija_upload.html",
        {
            "Donemmynaija_genres": Donemmynaija_genres,
            "Donemmynaija_default_artist": Donemmynaija_profile.Donemmynaija_display_name,
            "Donemmynaija_existing_tracks": existing_tracks,
            "Donemmynaija_active_section": "upload",
        },
    )


def Donemmynaija_profile_view(request, username=None):
    User = get_user_model()
    target_user = (
        get_object_or_404(User, username=username)
        if username
        else request.user
    )
    if not target_user.is_authenticated:
        query = urlencode({"auth_required": "1", "next": reverse("Donemmynaija_profile")})
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    profile, _ = Donemmynaija_Profile.objects.get_or_create(
        Donemmynaija_user=target_user,
        defaults={"Donemmynaija_email": target_user.email or ""},
    )
    is_owner = request.user.is_authenticated and request.user.pk == target_user.pk
    is_following = (
        request.user.is_authenticated
        and profile.Donemmynaija_followers.filter(pk=request.user.pk).exists()
    )

    if request.method == "POST" and is_owner:
        email_val = (request.POST.get("email") or "").strip()
        profile.Donemmynaija_email = email_val
        profile.Donemmynaija_stage_name = request.POST.get("stage_name", "").strip()
        profile.Donemmynaija_bio = request.POST.get("bio", "").strip()
        if request.FILES.get("avatar"):
            profile.Donemmynaija_avatar = request.FILES["avatar"]
        if request.FILES.get("banner"):
            profile.Donemmynaija_banner = request.FILES["banner"]
        profile.save()
        if email_val and email_val != target_user.email:
            target_user.email = email_val
            target_user.save(update_fields=["email"])
        messages.success(request, "Profile updated.")
        return redirect("Donemmynaija_profile")

    user_tracks = list(
        Donemmynaija_Track.objects.filter(Donemmynaija_uploader=target_user)
        .select_related("Donemmynaija_genre", "Donemmynaija_album")
        .prefetch_related("Donemmynaija_featured_users")
    )
    featured_tracks = list(
        Donemmynaija_Track.objects.filter(Donemmynaija_featured_users=target_user)
        .select_related("Donemmynaija_genre", "Donemmynaija_album")
        .distinct()[:12]
    )
    user_albums = list(
        Donemmynaija_Album.objects.filter(Donemmynaija_uploader=target_user)
        .prefetch_related("tracks")[:12]
    )
    total_plays = sum(t.Donemmynaija_plays for t in user_tracks)
    top_songs = sorted(user_tracks, key=lambda t: t.Donemmynaija_plays, reverse=True)[:12]
    highlighted_tracks = user_tracks[:6]

    return render(
        request,
        "music_app/Donemmynaija_profile.html",
        {
            "Donemmynaija_profile": profile,
            "Donemmynaija_target_user": target_user,
            "Donemmynaija_is_owner": is_owner,
            "Donemmynaija_is_following": is_following,
            "Donemmynaija_followers_count": profile.Donemmynaija_followers.count(),
            "Donemmynaija_total_plays": total_plays,
            "Donemmynaija_tracks": user_tracks,
            "Donemmynaija_top_songs": top_songs,
            "Donemmynaija_highlighted_tracks": highlighted_tracks,
            "Donemmynaija_featured_tracks": featured_tracks,
            "Donemmynaija_albums": user_albums,
            "Donemmynaija_active_section": "profile",
        },
    )


@require_POST
def Donemmynaija_toggle_follow_view(request, username):
    if not request.user.is_authenticated:
        query = urlencode({"auth_required": "1", "next": request.path})
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    User = get_user_model()
    target_user = get_object_or_404(User, username=username)
    if target_user.pk == request.user.pk:
        messages.info(request, "You cannot follow your own profile.")
        return redirect("Donemmynaija_profile")

    profile, _ = Donemmynaija_Profile.objects.get_or_create(Donemmynaija_user=target_user)
    if profile.Donemmynaija_followers.filter(pk=request.user.pk).exists():
        profile.Donemmynaija_followers.remove(request.user)
        messages.info(request, f"Unfollowed @{target_user.username}.")
    else:
        profile.Donemmynaija_followers.add(request.user)
        Donemmynaija_send_follower_email(target_user, request.user)
        messages.success(request, f"Following @{target_user.username}.")

    return redirect("Donemmynaija_profile_user", username=target_user.username)


def Donemmynaija_artist_dashboard_view(request):
    if not request.user.is_authenticated:
        query = urlencode(
            {"auth_required": "1", "next": reverse("Donemmynaija_artist_dashboard")}
        )
        return redirect(f"{reverse('Donemmynaija_discover')}?{query}")

    Donemmynaija_tracks = Donemmynaija_Track.objects.filter(
        Donemmynaija_uploader=request.user
    ).select_related("Donemmynaija_genre", "Donemmynaija_album")
    Donemmynaija_albums = Donemmynaija_Album.objects.filter(
        Donemmynaija_uploader=request.user
    ).prefetch_related("tracks")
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
    track = get_object_or_404(
        Donemmynaija_Track.objects.select_related("Donemmynaija_uploader", "Donemmynaija_album"),
        pk=track_id,
    )
    Donemmynaija_Track.objects.filter(pk=track.pk).update(
        Donemmynaija_plays=F("Donemmynaija_plays") + 1
    )
    track.refresh_from_db()
    track.Donemmynaija_check_milestone()
    return JsonResponse({"Donemmynaija_plays": track.Donemmynaija_plays})