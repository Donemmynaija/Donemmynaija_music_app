import hashlib
import json
import secrets
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .emails import send_upload_congratulations_email
from .forms import (
    Donemmynaija_MonetizationVerificationForm,
    Donemmynaija_SignupForm,
)
from .models import (
    Donemmynaija_Album,
    Donemmynaija_BlacklistedIdentity,
    Donemmynaija_EmailChangeRequest,
    Donemmynaija_Follow,
    Donemmynaija_Genre,
    Donemmynaija_Notification,
    Donemmynaija_Profile,
    Donemmynaija_ReservedHandle,
    Donemmynaija_Track,
    Donemmynaija_TrackComment,
    Donemmynaija_TrackLike,
)
from .notifications import fanout_release_notifications, notify_profile
from .upload_validators import validate_3000_cover_image, validate_wav_audio

EMAIL_CODE_TTL_MINUTES = 15
PLAY_MILESTONES = (100, 1000, 10000, 100000, 200000)


def _get_or_create_profile(user):
    username = (user.username or "").strip().lower()
    profile, _ = Donemmynaija_Profile.objects.get_or_create(
        Donemmynaija_user=user,
        defaults={
            "Donemmynaija_username": username,
            "Donemmynaija_stage_name": username,
            "Donemmynaija_display_name": username,
            "Donemmynaija_email": user.email or "",
            "Donemmynaija_has_light_mark": True,
        },
    )
    return profile


def _hash_email_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _send_old_email_change_code(user, old_email: str, new_email: str, code: str):
    subject = "Donemmynaija Music — Confirm Your Email Address Change"
    body = (
        f"Hello @{user.username},\n\n"
        f"A request was made to change your account email from {old_email} to {new_email}.\n\n"
        f"Your verification code is: {code}\n"
        f"Enter this code on the Update Email tab within {EMAIL_CODE_TTL_MINUTES} minutes to activate {new_email}.\n\n"
        "If you did not request this change, ignore this email—your current email remains active."
    )
    send_mail(
        subject=subject,
        message=body,
        from_email=None,
        recipient_list=[old_email],
        fail_silently=False,
    )


def _fanout_follower_activity(actor_profile, title, message, target_url):
    follower_links = (
        Donemmynaija_Follow.objects.filter(Donemmynaija_artist=actor_profile)
        .select_related("Donemmynaija_follower__Donemmynaija_user")[:250]
    )
    rows = [
        Donemmynaija_Notification(
            Donemmynaija_recipient=link.Donemmynaija_follower.Donemmynaija_user,
            Donemmynaija_actor=actor_profile,
            Donemmynaija_kind=Donemmynaija_Notification.Kind.FOLLOWER_ACTIVITY,
            Donemmynaija_channel=Donemmynaija_Notification.Channel.CIRCLE,
            Donemmynaija_title=title[:140],
            Donemmynaija_message=message[:280],
            Donemmynaija_target_url=target_url or "/",
        )
        for link in follower_links
        if link.Donemmynaija_follower.Donemmynaija_user_id != actor_profile.Donemmynaija_user_id
    ]
    if rows:
        Donemmynaija_Notification.objects.bulk_create(rows, ignore_conflicts=True)


def _run_platform_search(query: str, search_type: str = "all", genre: str = "", sort: str = "relevance"):
    q = (query or "").strip()
    stype = (search_type or "all").strip().lower()
    if stype not in {"all", "artists", "albums", "songs", "credits"}:
        stype = "all"
    genre_clean = (genre or "").strip()
    sort_clean = (sort or "relevance").strip().lower()

    tracks_qs = Donemmynaija_Track.objects.select_related(
        "Donemmynaija_artist", "Donemmynaija_album"
    ).filter(Donemmynaija_is_published=True)

    albums_qs = Donemmynaija_Album.objects.select_related("Donemmynaija_artist")
    artists_qs = Donemmynaija_Profile.objects.filter(Donemmynaija_is_deactivated=False)

    if genre_clean and genre_clean.lower() != "all":
        tracks_qs = tracks_qs.filter(Donemmynaija_genre__iexact=genre_clean)
        albums_qs = albums_qs.filter(Donemmynaija_genre__iexact=genre_clean)
        artists_qs = artists_qs.filter(Donemmynaija_primary_genre__iexact=genre_clean)

    if q:
        track_filter = (
            Q(Donemmynaija_title__icontains=q)
            | Q(Donemmynaija_featured__icontains=q)
            | Q(Donemmynaija_producer__icontains=q)
            | Q(Donemmynaija_artist__Donemmynaija_username__icontains=q)
            | Q(Donemmynaija_artist__Donemmynaija_display_name__icontains=q)
        )
        album_filter = (
            Q(Donemmynaija_title__icontains=q)
            | Q(Donemmynaija_artist__Donemmynaija_username__icontains=q)
            | Q(Donemmynaija_artist__Donemmynaija_display_name__icontains=q)
        )
        artist_filter = (
            Q(Donemmynaija_username__icontains=q)
            | Q(Donemmynaija_stage_name__icontains=q)
            | Q(Donemmynaija_display_name__icontains=q)
            | Q(Donemmynaija_primary_genre__icontains=q)
        )

        tracks_qs = tracks_qs.filter(track_filter)
        albums_qs = albums_qs.filter(album_filter)
        artists_qs = artists_qs.filter(artist_filter)

    credits_qs = Donemmynaija_Track.objects.none()
    if q:
        credits_qs = (
            Donemmynaija_Track.objects.select_related("Donemmynaija_artist", "Donemmynaija_album")
            .filter(Donemmynaija_is_published=True)
            .filter(
                Q(Donemmynaija_producer__icontains=q)
                | Q(Donemmynaija_featured__icontains=q)
            )
        )

    def _track_score(t):
        ql = q.lower()
        score = 0
        if ql:
            title_l = (t.Donemmynaija_title or "").lower()
            artist_l = (t.Donemmynaija_artist.Donemmynaija_display_name or "").lower()
            handle_l = (t.Donemmynaija_artist.Donemmynaija_username or "").lower()
            if title_l == ql or handle_l == ql:
                score += 100
            elif title_l.startswith(ql) or artist_l.startswith(ql):
                score += 60
            elif ql in title_l:
                score += 40
            elif ql in (t.Donemmynaija_featured or "").lower() or ql in (t.Donemmynaija_producer or "").lower():
                score += 25
        score += min(int(t.Donemmynaija_plays or 0), 100000) / 10000.0
        return score

    tracks_list = list(tracks_qs[:80])
    albums_list = list(albums_qs[:40])
    artists_list = list(artists_qs[:30])
    credits_list = list(credits_qs[:40])

    if sort_clean == "plays":
        tracks_list.sort(key=lambda t: int(t.Donemmynaija_plays or 0), reverse=True)
    elif sort_clean == "newest":
        tracks_list.sort(key=lambda t: t.Donemmynaija_created_at, reverse=True)
    else:
        tracks_list.sort(key=_track_score, reverse=True)

    counts = {
        "all": len(artists_list) + len(albums_list) + len(tracks_list),
        "artists": len(artists_list),
        "albums": len(albums_list),
        "songs": len(tracks_list),
        "credits": len(credits_list),
    }

    return {
        "query": q,
        "search_type": stype,
        "genre": genre_clean or "all",
        "sort": sort_clean,
        "artists": artists_list,
        "albums": albums_list,
        "tracks": tracks_list,
        "credits": credits_list,
        "counts": counts,
    }


@require_GET
def Donemmynaija_api_search_view(request):
    q = (request.GET.get("q") or "").strip()
    if len(q) < 1:
        return JsonResponse({"artists": [], "albums": [], "tracks": []})

    result = _run_platform_search(q=q, search_type="all")
    followed_ids = set()
    my_profile_id = None
    if request.user.is_authenticated:
        my_profile = _get_or_create_profile(request.user)
        my_profile_id = my_profile.pk
        followed_ids = set(
            Donemmynaija_Follow.objects.filter(
                Donemmynaija_follower=my_profile
            ).values_list("Donemmynaija_artist_id", flat=True)
        )

    artists = [
        {
            "username": p.Donemmynaija_username,
            "display_name": p.Donemmynaija_display_name or p.Donemmynaija_username,
            "genre": p.Donemmynaija_primary_genre or "Afrobeats",
            "verified": bool(p.Donemmynaija_is_blue_verified),
            "avatar_url": p.Donemmynaija_avatar.url if p.Donemmynaija_avatar else "",
            "initials": p.Donemmynaija_initials,
            "followers_count": int(p.Donemmynaija_followers_count or 0),
            "following_count": int(p.Donemmynaija_following_count or 0),
            "is_following": p.pk in followed_ids,
            "is_self": my_profile_id == p.pk,
            "url": reverse("Donemmynaija_artist_profile", kwargs={"username": p.Donemmynaija_username}),
        }
        for p in result["artists"][:5]
    ]
    albums = [
        {
            "id": a.id,
            "title": a.Donemmynaija_title,
            "artist": a.Donemmynaija_artist.Donemmynaija_display_name or a.Donemmynaija_artist.Donemmynaija_username,
            "cover_url": a.Donemmynaija_cover_file.url if a.Donemmynaija_cover_file else "",
            "url": reverse("Donemmynaija_album_detail", kwargs={"album_id": a.id}),
        }
        for a in result["albums"][:5]
    ]
    tracks = [
        {
            "id": t.id,
            "title": t.Donemmynaija_title,
            "artist": t.Donemmynaija_artist.Donemmynaija_display_name or t.Donemmynaija_artist.Donemmynaija_username,
            "featured": t.Donemmynaija_featured or "",
            "producer": t.Donemmynaija_producer or "",
            "plays": t.Donemmynaija_plays,
            "audio_url": t.Donemmynaija_audio_file.url if t.Donemmynaija_audio_file else "",
            "cover_url": t.Donemmynaija_effective_cover.url if t.Donemmynaija_effective_cover else "",
        }
        for t in result["tracks"][:6]
    ]
    return JsonResponse({"artists": artists, "albums": albums, "tracks": tracks})


def Donemmynaija_discover_view(request):
    query = (request.GET.get("q") or "").strip()
    genre = (request.GET.get("genre") or "").strip()
    section = (request.GET.get("section") or "discover").strip().lower()
    search_type = (request.GET.get("type") or "all").strip().lower()
    sort = (request.GET.get("sort") or ("plays" if section == "charts" else "relevance")).strip().lower()

    search_data = _run_platform_search(
        query=query,
        search_type=search_type,
        genre=genre,
        sort=sort,
    )

    liked_track_ids = set()
    followed_artist_ids = set()
    my_profile = None
    if request.user.is_authenticated:
        my_profile = _get_or_create_profile(request.user)
        liked_track_ids = set(
            Donemmynaija_TrackLike.objects.filter(Donemmynaija_user=request.user).values_list(
                "Donemmynaija_track_id", flat=True
            )
        )
        followed_artist_ids = set(
            Donemmynaija_Follow.objects.filter(Donemmynaija_follower=my_profile).values_list(
                "Donemmynaija_artist_id", flat=True
            )
        )

    context = {
        "Donemmynaija_query": query,
        "Donemmynaija_selected_genre": genre or "All",
        "Donemmynaija_active_genre": (genre or "all").lower(),
        "Donemmynaija_genres": Donemmynaija_Genre.objects.all(),
        "Donemmynaija_active_section": "charts" if section == "charts" else "discover",
        "Donemmynaija_search_type": search_data["search_type"],
        "Donemmynaija_search_sort": search_data["sort"],
        "Donemmynaija_search_counts": search_data["counts"],
        "Donemmynaija_artists": search_data["artists"][:12],
        "Donemmynaija_tracks": search_data["tracks"][:40],
        "Donemmynaija_albums": search_data["albums"][:20],
        "Donemmynaija_credit_tracks": search_data["credits"][:25],
        "Donemmynaija_liked_track_ids": liked_track_ids,
        "Donemmynaija_followed_artist_ids": followed_artist_ids,
        "Donemmynaija_my_profile": my_profile,
        "Donemmynaija_signup_form": Donemmynaija_SignupForm(),
    }
    return render(request, "music_app/Donemmynaija_discover.html", context)


def Donemmynaija_artist_profile_view(request, username):
    artist_profile = get_object_or_404(
        Donemmynaija_Profile,
        Donemmynaija_username=username.strip().lower(),
        Donemmynaija_is_deactivated=False,
    )

    my_profile = None
    is_following = False
    liked_track_ids = set()
    if request.user.is_authenticated:
        my_profile = _get_or_create_profile(request.user)
        if my_profile.pk == artist_profile.pk:
            return redirect("Donemmynaija_profile")
        is_following = Donemmynaija_Follow.objects.filter(
            Donemmynaija_follower=my_profile,
            Donemmynaija_artist=artist_profile,
        ).exists()
        liked_track_ids = set(
            Donemmynaija_TrackLike.objects.filter(Donemmynaija_user=request.user).values_list(
                "Donemmynaija_track_id", flat=True
            )
        )

    albums = artist_profile.Donemmynaija_albums.prefetch_related("Donemmynaija_tracks").all()
    all_tracks = list(
        artist_profile.Donemmynaija_tracks.select_related("Donemmynaija_album")
        .filter(Donemmynaija_is_published=True)
    )
    songs = [
        t for t in all_tracks
        if t.Donemmynaija_kind != Donemmynaija_Track.UploadKind.NON_MUSICAL
        and not t.Donemmynaija_is_album_track
    ]
    album_tracks = [t for t in all_tracks if t.Donemmynaija_is_album_track]
    other_uploads = [
        t for t in all_tracks
        if t.Donemmynaija_kind == Donemmynaija_Track.UploadKind.NON_MUSICAL
    ]

    context = {
        "Donemmynaija_active_section": "discover",
        "Donemmynaija_profile_view_obj": artist_profile,
        "Donemmynaija_my_profile": my_profile,
        "Donemmynaija_is_following": is_following,
        "Donemmynaija_albums": albums,
        "Donemmynaija_songs": songs,
        "Donemmynaija_album_tracks": album_tracks,
        "Donemmynaija_other_uploads": other_uploads,
        "Donemmynaija_tracks": all_tracks,
        "Donemmynaija_liked_track_ids": liked_track_ids,
        "Donemmynaija_signup_form": Donemmynaija_SignupForm(),
    }
    return render(request, "music_app/Donemmynaija_public_profile.html", context)


def Donemmynaija_album_detail_view(request, album_id):
    album = get_object_or_404(
        Donemmynaija_Album.objects.select_related("Donemmynaija_artist"),
        pk=album_id,
    )
    tracks = album.Donemmynaija_tracks.filter(Donemmynaija_is_published=True)
    context = {
        "Donemmynaija_active_section": "discover",
        "Donemmynaija_album": album,
        "Donemmynaija_tracks": tracks,
        "Donemmynaija_signup_form": Donemmynaija_SignupForm(),
    }
    return render(request, "music_app/Donemmynaija_album_detail.html", context)


@require_POST
def Donemmynaija_signin_view(request):
    identifier = (request.POST.get("username") or "").strip().lower()
    password = request.POST.get("password") or ""
    next_url = request.POST.get("next") or "/"

    if Donemmynaija_BlacklistedIdentity.objects.filter(
        Q(Donemmynaija_username__iexact=identifier)
        | Q(Donemmynaija_email__iexact=identifier)
    ).exists():
        messages.error(
            request,
            "This account has been permanently deactivated and can no longer sign in.",
        )
        return redirect(next_url)

    matched_user = User.objects.filter(
        Q(username__iexact=identifier) | Q(email__iexact=identifier)
    ).first()
    lookup_username = matched_user.username if matched_user else identifier

    user = authenticate(request, username=lookup_username, password=password)
    if user is None:
        messages.error(request, "Invalid username/email or password.")
        return redirect(next_url)

    profile = _get_or_create_profile(user)
    if not user.is_active or profile.Donemmynaija_is_deactivated:
        messages.error(
            request,
            "This account has been permanently deactivated and can no longer sign in.",
        )
        return redirect(next_url)

    login(request, user)
    messages.success(request, f"Welcome back, @{profile.Donemmynaija_username}.")
    return redirect(next_url)


@require_POST
def Donemmynaija_signup_view(request):
    next_url = request.POST.get("next") or "/"
    form = Donemmynaija_SignupForm(request.POST)
    if not form.is_valid():
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, err)
        return redirect(next_url)

    username = form.cleaned_data["username"]
    email = form.cleaned_data["email"]
    password = form.cleaned_data["password1"]

    with transaction.atomic():
        user = User.objects.create_user(username=username, email=email, password=password)
        profile, _ = Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=user,
            defaults={
                "Donemmynaija_username": username,
                "Donemmynaija_stage_name": username,
                "Donemmynaija_display_name": username,
                "Donemmynaija_email": email,
                "Donemmynaija_has_light_mark": True,
                "Donemmynaija_is_blue_verified": False,
                "Donemmynaija_monetization_enabled": False,
            },
        )
        notify_profile(
            recipient_profile=profile,
            kind=Donemmynaija_Notification.Kind.SYSTEM,
            title="Welcome to Donemmynaija Music",
            message="Your Light Verification Mark is active. Upload WAV tracks or follow artists.",
            target_url=reverse("Donemmynaija_profile"),
            channel=Donemmynaija_Notification.Channel.DIRECT,
        )

    login(request, user)
    messages.success(
        request,
        f"Account created as @{username} with the light verification mark. You can stream immediately.",
    )
    return redirect(next_url)


@require_POST
def Donemmynaija_signout_view(request):
    logout(request)
    messages.info(request, "You have signed out.")
    return redirect("/")


@login_required
def Donemmynaija_profile_view(request):
    profile = _get_or_create_profile(request.user)
    context = {
        "Donemmynaija_active_section": "profile",
        "Donemmynaija_profile_view_obj": profile,
        "Donemmynaija_tracks": profile.Donemmynaija_tracks.all(),
        "Donemmynaija_albums": profile.Donemmynaija_albums.all(),
    }
    return render(request, "music_app/Donemmynaija_profile.html", context)


@login_required
def Donemmynaija_edit_profile_view(request):
    profile = _get_or_create_profile(request.user)
    active_tab = (request.POST.get("tab") or request.GET.get("tab") or "basic").strip().lower()
    current_email = (request.user.email or profile.Donemmynaija_email or "").strip().lower()

    pending_email_req = (
        Donemmynaija_EmailChangeRequest.objects.filter(
            Donemmynaija_user=request.user,
            Donemmynaija_is_used=False,
            Donemmynaija_expires_at__gt=timezone.now(),
        )
        .order_by("-Donemmynaija_created_at")
        .first()
    )

    if request.method == "POST":
        action = (request.POST.get("action") or "save_basic").strip()

        if action == "save_basic":
            display_name = (request.POST.get("display_name") or "").strip()
            bio = (request.POST.get("bio") or "").strip()[:750]
            country = (request.POST.get("country") or "").strip()
            city = (request.POST.get("city") or "").strip()
            primary_genre = (request.POST.get("primary_genre") or "").strip()

            if display_name:
                profile.Donemmynaija_display_name = display_name
            profile.Donemmynaija_bio = bio
            if country:
                profile.Donemmynaija_country = country
            if city:
                profile.Donemmynaija_city = city
            if primary_genre:
                profile.Donemmynaija_primary_genre = primary_genre

            profile.Donemmynaija_instagram_url = (request.POST.get("instagram_url") or "").strip()
            profile.Donemmynaija_facebook_url = (request.POST.get("facebook_url") or "").strip()
            profile.Donemmynaija_tiktok_url = (request.POST.get("tiktok_url") or "").strip()
            profile.Donemmynaija_x_url = (request.POST.get("x_url") or "").strip()

            if request.POST.get("remove_avatar") == "1":
                profile.Donemmynaija_avatar.delete(save=False)
                profile.Donemmynaija_avatar = None
            elif "avatar" in request.FILES:
                profile.Donemmynaija_avatar = request.FILES["avatar"]

            if request.POST.get("remove_banner") == "1":
                profile.Donemmynaija_banner.delete(save=False)
                profile.Donemmynaija_banner = None
            elif "banner" in request.FILES:
                profile.Donemmynaija_banner = request.FILES["banner"]

            profile.save()
            messages.success(request, "Profile updated across all pages.")
            return redirect(f"{request.path}?tab=basic")

        if action == "change_password":
            current_pw = request.POST.get("current_password") or ""
            new_pw1 = request.POST.get("new_password1") or ""
            new_pw2 = request.POST.get("new_password2") or ""
            if not request.user.check_password(current_pw):
                messages.error(request, "Current password is incorrect.")
            elif len(new_pw1) < 8:
                messages.error(request, "New password must be at least 8 characters.")
            elif new_pw1 != new_pw2:
                messages.error(request, "New passwords do not match.")
            else:
                request.user.set_password(new_pw1)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Password updated.")
            return redirect(f"{request.path}?tab=password")

        if action == "send_email_code":
            new_email = (request.POST.get("new_email") or "").strip().lower()
            if not current_email:
                messages.error(request, "No previous email address is on file.")
                return redirect(f"{request.path}?tab=email")
            if not new_email or "@" not in new_email:
                messages.error(request, "Enter a valid new email or Gmail address.")
                return redirect(f"{request.path}?tab=email")
            if new_email == current_email:
                messages.error(request, "New email must be different from your current email.")
                return redirect(f"{request.path}?tab=email")
            if Donemmynaija_BlacklistedIdentity.objects.filter(
                Donemmynaija_email__iexact=new_email
            ).exists():
                messages.error(request, "That email belonged to a deactivated account and cannot be used.")
                return redirect(f"{request.path}?tab=email")
            if User.objects.filter(email__iexact=new_email).exclude(pk=request.user.pk).exists():
                messages.error(request, "That email address is already registered to another account.")
                return redirect(f"{request.path}?tab=email")

            code = f"{secrets.randbelow(1000000):06d}"
            with transaction.atomic():
                Donemmynaija_EmailChangeRequest.objects.filter(
                    Donemmynaija_user=request.user,
                    Donemmynaija_is_used=False,
                ).update(Donemmynaija_is_used=True)
                Donemmynaija_EmailChangeRequest.objects.create(
                    Donemmynaija_user=request.user,
                    Donemmynaija_old_email=current_email,
                    Donemmynaija_new_email=new_email,
                    Donemmynaija_code_hash=_hash_email_code(code),
                    Donemmynaija_expires_at=timezone.now() + timedelta(minutes=EMAIL_CODE_TTL_MINUTES),
                )

            try:
                _send_old_email_change_code(request.user, current_email, new_email, code)
                messages.success(
                    request,
                    f"Verification code sent to your previous email ({current_email}). Enter it below to activate {new_email}.",
                )
            except Exception:
                messages.error(
                    request,
                    "Could not send verification email right now. Check your email backend settings and try again.",
                )
            return redirect(f"{request.path}?tab=email")

        if action == "verify_email_code":
            entered_code = (request.POST.get("verification_code") or "").strip()
            req_obj = (
                Donemmynaija_EmailChangeRequest.objects.filter(
                    Donemmynaija_user=request.user,
                    Donemmynaija_is_used=False,
                )
                .order_by("-Donemmynaija_created_at")
                .first()
            )
            if not req_obj:
                messages.error(request, "No active email change request found. Request a new code first.")
                return redirect(f"{request.path}?tab=email")
            if req_obj.is_expired:
                req_obj.Donemmynaija_is_used = True
                req_obj.save(update_fields=["Donemmynaija_is_used"])
                messages.error(request, "That code expired. Request a new verification code.")
                return redirect(f"{request.path}?tab=email")
            if req_obj.Donemmynaija_attempts >= req_obj.Donemmynaija_max_attempts:
                req_obj.Donemmynaija_is_used = True
                req_obj.save(update_fields=["Donemmynaija_is_used"])
                messages.error(request, "Too many invalid attempts. Request a new code.")
                return redirect(f"{request.path}?tab=email")

            if _hash_email_code(entered_code) != req_obj.Donemmynaija_code_hash:
                req_obj.Donemmynaija_attempts += 1
                req_obj.save(update_fields=["Donemmynaija_attempts"])
                remaining = max(0, req_obj.Donemmynaija_max_attempts - req_obj.Donemmynaija_attempts)
                messages.error(request, f"Invalid code. {remaining} attempt(s) remaining.")
                return redirect(f"{request.path}?tab=email")

            new_email = req_obj.Donemmynaija_new_email
            if Donemmynaija_BlacklistedIdentity.objects.filter(
                Donemmynaija_email__iexact=new_email
            ).exists() or User.objects.filter(email__iexact=new_email).exclude(pk=request.user.pk).exists():
                req_obj.Donemmynaija_is_used = True
                req_obj.save(update_fields=["Donemmynaija_is_used"])
                messages.error(request, "This email is no longer available.")
                return redirect(f"{request.path}?tab=email")

            with transaction.atomic():
                req_obj.Donemmynaija_is_used = True
                req_obj.save(update_fields=["Donemmynaija_is_used"])
                request.user.email = new_email
                request.user.save(update_fields=["email"])
                profile.Donemmynaija_email = new_email
                profile.save(update_fields=["Donemmynaija_email"])

            messages.success(request, f"Verified! Your new email address ({new_email}) is now active.")
            return redirect(f"{request.path}?tab=email")

        if action == "cancel_email_change":
            Donemmynaija_EmailChangeRequest.objects.filter(
                Donemmynaija_user=request.user,
                Donemmynaija_is_used=False,
            ).update(Donemmynaija_is_used=True)
            messages.info(request, "Pending email change cancelled.")
            return redirect(f"{request.path}?tab=email")

        if action == "deactivate_account":
            confirm_word = (request.POST.get("confirm_word") or "").strip()
            if confirm_word != "DEACTIVATE":
                messages.error(
                    request,
                    "You must type DEACTIVATE in capital letters to permanently deactivate your account.",
                )
                return redirect(f"{request.path}?tab=deactivate")

            user = request.user
            handle = (profile.Donemmynaija_username or user.username or "").strip().lower()
            email = (
                user.email
                or profile.Donemmynaija_email
                or f"{handle}@deactivated.local"
            ).strip().lower()

            with transaction.atomic():
                Donemmynaija_BlacklistedIdentity.objects.get_or_create(
                    Donemmynaija_username=handle,
                    defaults={
                        "Donemmynaija_email": email,
                        "Donemmynaija_reason": "user_deactivated",
                    },
                )
                Donemmynaija_ReservedHandle.objects.filter(
                    Donemmynaija_handle=handle
                ).update(Donemmynaija_is_active=False)

                profile.Donemmynaija_is_deactivated = True
                profile.Donemmynaija_deactivated_at = timezone.now()
                profile.Donemmynaija_monetization_enabled = False
                profile.Donemmynaija_is_blue_verified = False
                profile.save(
                    update_fields=[
                        "Donemmynaija_is_deactivated",
                        "Donemmynaija_deactivated_at",
                        "Donemmynaija_monetization_enabled",
                        "Donemmynaija_is_blue_verified",
                    ]
                )

                user.is_active = False
                user.set_unusable_password()
                user.save(update_fields=["is_active", "password"])

            logout(request)
            messages.info(
                request,
                "Your account has been permanently deactivated. Its sign-up and sign-in details can never be used again.",
            )
            return redirect("Donemmynaija_discover")

    context = {
        "Donemmynaija_active_section": "profile",
        "Donemmynaija_active_tab": active_tab,
        "Donemmynaija_profile_view_obj": profile,
        "Donemmynaija_genres": Donemmynaija_Genre.objects.all(),
        "Donemmynaija_pending_email_req": pending_email_req,
    }
    return render(request, "music_app/Donemmynaija_edit_profile.html", context)


@login_required
def Donemmynaija_artist_dashboard_view(request):
    profile = _get_or_create_profile(request.user)
    verification_form = Donemmynaija_MonetizationVerificationForm(
        profile=profile,
        initial={
            "instagram_url": profile.Donemmynaija_instagram_url,
            "facebook_url": profile.Donemmynaija_facebook_url,
            "tiktok_url": profile.Donemmynaija_tiktok_url,
            "x_url": profile.Donemmynaija_x_url,
        },
    )

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "opt_out_monetization":
            profile.Donemmynaija_monetization_enabled = False
            profile.Donemmynaija_is_blue_verified = False
            profile.Donemmynaija_monetization_status = (
                Donemmynaija_Profile.MonetizationStatus.NOT_APPLIED
            )
            profile.Donemmynaija_last_review_note = (
                "Opted out of monetization (keeping free Light Mark streaming)."
            )
            profile.save(
                update_fields=[
                    "Donemmynaija_monetization_enabled",
                    "Donemmynaija_is_blue_verified",
                    "Donemmynaija_monetization_status",
                    "Donemmynaija_last_review_note",
                ]
            )
            messages.info(request, "Monetization disabled. You remain on the free Light Mark.")
            return redirect("Donemmynaija_artist_dashboard")

        if action == "verify_monetization":
            if profile.Donemmynaija_is_blocked:
                messages.error(
                    request,
                    f"Monetization verification is blocked until {profile.Donemmynaija_blocked_until:%Y-%m-%d}.",
                )
                return redirect("Donemmynaija_artist_dashboard")

            verification_form = Donemmynaija_MonetizationVerificationForm(
                request.POST, profile=profile
            )
            links_valid = verification_form.is_valid()
            songs_ok = profile.Donemmynaija_songs_count >= Donemmynaija_Profile.MONETIZATION_MIN_SONGS
            followers_ok = (
                profile.Donemmynaija_followers_count >= Donemmynaija_Profile.MONETIZATION_MIN_FOLLOWERS
            )
            plays_ok = profile.Donemmynaija_total_plays >= Donemmynaija_Profile.MONETIZATION_MIN_PLAYS

            if links_valid and songs_ok and followers_ok and plays_ok:
                ok, msg = profile.evaluate_monetization_verification(
                    verification_form.cleaned_data["instagram_url"],
                    verification_form.cleaned_data["facebook_url"],
                    verification_form.cleaned_data["tiktok_url"],
                    verification_form.cleaned_data["x_url"],
                )
                if ok:
                    notify_profile(
                        recipient_profile=profile,
                        kind=Donemmynaija_Notification.Kind.MONETIZATION,
                        title="Full Blue Mark & Monetization Approved",
                        message="Your handles and thresholds passed verification.",
                        target_url=reverse("Donemmynaija_artist_dashboard"),
                        channel=Donemmynaija_Notification.Channel.DIRECT,
                    )
                    messages.success(request, msg)
                else:
                    notify_profile(
                        recipient_profile=profile,
                        kind=Donemmynaija_Notification.Kind.MONETIZATION,
                        title="Monetization Verification Update",
                        message=msg,
                        target_url=reverse("Donemmynaija_artist_dashboard"),
                        channel=Donemmynaija_Notification.Channel.DIRECT,
                    )
                    messages.error(request, msg)
            else:
                profile.Donemmynaija_failed_attempts += 1
                reasons = []
                if not links_valid:
                    reasons.append(f"social links must all match @{profile.Donemmynaija_username}")
                if not songs_ok:
                    reasons.append(f"need at least {Donemmynaija_Profile.MONETIZATION_MIN_SONGS} songs")
                if not followers_ok:
                    reasons.append(f"need {Donemmynaija_Profile.MONETIZATION_MIN_FOLLOWERS} followers")
                if not plays_ok:
                    reasons.append(f"need {Donemmynaija_Profile.MONETIZATION_MIN_PLAYS} plays")

                profile.Donemmynaija_is_blue_verified = False
                profile.Donemmynaija_monetization_enabled = False

                if profile.Donemmynaija_failed_attempts >= Donemmynaija_Profile.MAX_VERIFICATION_ATTEMPTS:
                    profile.Donemmynaija_blocked_until = timezone.now() + timedelta(
                        days=Donemmynaija_Profile.COOLDOWN_DAYS
                    )
                    profile.Donemmynaija_monetization_status = (
                        Donemmynaija_Profile.MonetizationStatus.BLOCKED
                    )
                    profile.Donemmynaija_last_review_note = (
                        "3 failed attempts. Blocked for 3 months."
                    )
                    messages.error(
                        request,
                        "3 verification attempts failed. You are blocked from reapplying for 3 months.",
                    )
                else:
                    remaining = (
                        Donemmynaija_Profile.MAX_VERIFICATION_ATTEMPTS
                        - profile.Donemmynaija_failed_attempts
                    )
                    profile.Donemmynaija_monetization_status = (
                        Donemmynaija_Profile.MonetizationStatus.REJECTED
                    )
                    profile.Donemmynaija_last_review_note = "; ".join(reasons)
                    messages.error(
                        request,
                        f"Verification failed ({remaining} try left before 3-month block): {profile.Donemmynaija_last_review_note}",
                    )
                profile.save()
                notify_profile(
                    recipient_profile=profile,
                    kind=Donemmynaija_Notification.Kind.MONETIZATION,
                    title="Monetization Verification Failed",
                    message=profile.Donemmynaija_last_review_note,
                    target_url=reverse("Donemmynaija_artist_dashboard"),
                    channel=Donemmynaija_Notification.Channel.DIRECT,
                )
            return redirect("Donemmynaija_artist_dashboard")

    context = {
        "Donemmynaija_active_section": "dashboard",
        "Donemmynaija_profile_view_obj": profile,
        "Donemmynaija_verification_form": verification_form,
        "Donemmynaija_eligibility": profile.monetization_eligibility_report(),
        "Donemmynaija_tracks": profile.Donemmynaija_tracks.all(),
        "Donemmynaija_albums": profile.Donemmynaija_albums.all(),
    }
    return render(request, "music_app/Donemmynaija_dashboard.html", context)


@login_required
def Donemmynaija_upload_view(request):
    profile = _get_or_create_profile(request.user)
    if request.method == "POST":
        upload_type = (request.POST.get("upload_type") or "song").strip().lower()
        title = (request.POST.get("title") or "").strip()
        genre = (request.POST.get("genre") or "Afrobeats").strip()
        featured = (request.POST.get("featured") or "").strip()
        producer = (request.POST.get("producer") or "").strip()
        cover_file = request.FILES.get("cover_file")

        if not title:
            messages.error(request, "Please enter a title.")
            return redirect("Donemmynaija_upload")

        try:
            validate_3000_cover_image(cover_file)
        except ValidationError as exc:
            messages.error(request, exc.message)
            return redirect("Donemmynaija_upload")

        if upload_type == "album":
            ep_titles = request.POST.getlist("ep_track_title")
            ep_feats = request.POST.getlist("ep_track_featured")
            ep_prods = request.POST.getlist("ep_track_producer")
            ep_audios = request.FILES.getlist("ep_track_audio")
            ep_covers = request.FILES.getlist("ep_track_cover")

            prepared_tracks = []
            for idx, track_title in enumerate(ep_titles):
                clean_title = (track_title or "").strip()
                if not clean_title:
                    continue
                audio_file = ep_audios[idx] if idx < len(ep_audios) else None
                track_cover = ep_covers[idx] if idx < len(ep_covers) and ep_covers[idx] else cover_file
                try:
                    validate_wav_audio(audio_file)
                    if idx < len(ep_covers) and ep_covers[idx]:
                        validate_3000_cover_image(ep_covers[idx])
                except ValidationError as exc:
                    messages.error(request, f"Track '{clean_title}': {exc.message}")
                    return redirect("Donemmynaija_upload")

                prepared_tracks.append(
                    (
                        clean_title,
                        ep_feats[idx].strip() if idx < len(ep_feats) else "",
                        ep_prods[idx].strip() if idx < len(ep_prods) else producer,
                        audio_file,
                        track_cover,
                    )
                )

            if not prepared_tracks:
                messages.error(request, "Add at least one EP/Album track with a WAV audio file.")
                return redirect("Donemmynaija_upload")

            with transaction.atomic():
                album = Donemmynaija_Album.objects.create(
                    Donemmynaija_artist=profile,
                    Donemmynaija_title=title,
                    Donemmynaija_genre=genre,
                    Donemmynaija_release_type=(request.POST.get("release_type") or "EP").strip(),
                    Donemmynaija_cover_file=cover_file,
                )
                for clean_title, feat, prod, audio_file, track_cover in prepared_tracks:
                    Donemmynaija_Track.objects.create(
                        Donemmynaija_artist=profile,
                        Donemmynaija_album=album,
                        Donemmynaija_title=clean_title,
                        Donemmynaija_kind=Donemmynaija_Track.UploadKind.ALBUM_TRACK,
                        Donemmynaija_genre=genre,
                        Donemmynaija_featured=feat,
                        Donemmynaija_producer=prod,
                        Donemmynaija_audio_file=audio_file,
                        Donemmynaija_cover_file=track_cover,
                        Donemmynaija_is_album_track=True,
                    )

            album_url = reverse("Donemmynaija_album_detail", kwargs={"album_id": album.pk})
            fanout_release_notifications(profile, title, album_url)
            send_upload_congratulations_email(
                request.user, profile, "Album / EP", title, track_count=len(prepared_tracks)
            )
            messages.success(
                request,
                f"Congratulations! Your Album / EP '{title}' is published and a confirmation email was sent.",
            )
            return redirect("Donemmynaija_album_detail", album_id=album.pk)

        audio_file = request.FILES.get("audio_file")
        try:
            validate_wav_audio(audio_file)
        except ValidationError as exc:
            messages.error(request, exc.message)
            return redirect("Donemmynaija_upload")

        is_non_musical = upload_type == "non_musical"
        kind = (
            Donemmynaija_Track.UploadKind.NON_MUSICAL
            if is_non_musical
            else Donemmynaija_Track.UploadKind.SONG
        )
        release_label = "Non-Musical" if is_non_musical else "Song"

        track = Donemmynaija_Track.objects.create(
            Donemmynaija_artist=profile,
            Donemmynaija_title=title,
            Donemmynaija_kind=kind,
            Donemmynaija_genre=genre,
            Donemmynaija_featured=featured,
            Donemmynaija_producer=producer,
            Donemmynaija_audio_file=audio_file,
            Donemmynaija_cover_file=cover_file,
            Donemmynaija_is_album_track=False,
        )
        fanout_release_notifications(
            profile,
            title,
            reverse("Donemmynaija_discover"),
            track=track,
        )
        send_upload_congratulations_email(request.user, profile, release_label, title, track_count=1)
        messages.success(
            request,
            f"Congratulations! Your {release_label} '{title}' is submitted and a confirmation email was sent.",
        )
        return redirect("Donemmynaija_profile")

    context = {
        "Donemmynaija_active_section": "upload",
        "Donemmynaija_genres": Donemmynaija_Genre.objects.all(),
        "Donemmynaija_albums": profile.Donemmynaija_albums.all(),
    }
    return render(request, "music_app/Donemmynaija_upload.html", context)


def Donemmynaija_service_view(request):
    return render(
        request,
        "music_app/Donemmynaija_service.html",
        {"Donemmynaija_active_section": "service"},
    )


@login_required
@require_POST
def Donemmynaija_toggle_follow_view(request, username):
    target_profile = get_object_or_404(
        Donemmynaija_Profile, Donemmynaija_username=username.strip().lower()
    )
    my_profile = _get_or_create_profile(request.user)
    if target_profile.pk == my_profile.pk:
        return JsonResponse({"error": "Cannot follow yourself."}, status=400)

    link, created = Donemmynaija_Follow.objects.get_or_create(
        Donemmynaija_follower=my_profile, Donemmynaija_artist=target_profile
    )
    if not created:
        link.delete()
        following = False
    else:
        following = True
        notify_profile(
            recipient_profile=target_profile,
            kind=Donemmynaija_Notification.Kind.FOLLOW,
            title=f"@{my_profile.Donemmynaija_username} followed you",
            message="New listener in your Donemmynaija circle.",
            target_url=reverse("Donemmynaija_profile"),
            actor_profile=my_profile,
            channel=Donemmynaija_Notification.Channel.DIRECT,
        )
        _fanout_follower_activity(
            actor_profile=my_profile,
            title=f"@{my_profile.Donemmynaija_username} followed @{target_profile.Donemmynaija_username}",
            message="Circle activity update.",
            target_url=reverse("Donemmynaija_discover"),
        )

    count = target_profile.Donemmynaija_follower_links.count()
    target_profile.Donemmynaija_followers_count = count
    target_profile.save(update_fields=["Donemmynaija_followers_count"])

    my_following_count = my_profile.Donemmynaija_following_links.count()
    my_profile.Donemmynaija_following_count = my_following_count
    my_profile.save(update_fields=["Donemmynaija_following_count"])

    return JsonResponse({"following": following, "followers": count})


@login_required
@require_POST
def Donemmynaija_toggle_like_view(request, track_id):
    track = get_object_or_404(
        Donemmynaija_Track.objects.select_related("Donemmynaija_artist"), pk=track_id
    )
    my_profile = _get_or_create_profile(request.user)
    like, created = Donemmynaija_TrackLike.objects.get_or_create(
        Donemmynaija_user=request.user, Donemmynaija_track=track
    )
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
        notify_profile(
            recipient_profile=track.Donemmynaija_artist,
            kind=Donemmynaija_Notification.Kind.LIKE,
            title=f"@{my_profile.Donemmynaija_username} liked “{track.Donemmynaija_title}”",
            message="Tap to open Discover and see your track.",
            target_url=reverse("Donemmynaija_discover"),
            actor_profile=my_profile,
            track=track,
            channel=Donemmynaija_Notification.Channel.DIRECT,
        )

    count = track.Donemmynaija_likes.count()
    track.Donemmynaija_likes_count = count
    track.save(update_fields=["Donemmynaija_likes_count"])
    return JsonResponse({"liked": liked, "likes": count})


@login_required
@require_POST
def Donemmynaija_add_comment_view(request, track_id):
    track = get_object_or_404(
        Donemmynaija_Track.objects.select_related("Donemmynaija_artist"), pk=track_id
    )
    my_profile = _get_or_create_profile(request.user)
    body = (request.POST.get("body") or "").strip()
    if not body:
        messages.error(request, "Comment cannot be empty.")
        return redirect(request.META.get("HTTP_REFERER") or "/")
    Donemmynaija_TrackComment.objects.create(
        Donemmynaija_user=request.user, Donemmynaija_track=track, Donemmynaija_body=body
    )
    notify_profile(
        recipient_profile=track.Donemmynaija_artist,
        kind=Donemmynaija_Notification.Kind.COMMENT,
        title=f"@{my_profile.Donemmynaija_username} commented on “{track.Donemmynaija_title}”",
        message=body[:180],
        target_url=reverse("Donemmynaija_discover"),
        actor_profile=my_profile,
        track=track,
        channel=Donemmynaija_Notification.Channel.DIRECT,
    )
    messages.success(request, "Comment posted.")
    return redirect(request.META.get("HTTP_REFERER") or "/")


def Donemmynaija_api_artists_view(request):
    q = (request.GET.get("q") or "").strip().lstrip("@").lower()
    profiles = Donemmynaija_Profile.objects.filter(
        Q(Donemmynaija_username__icontains=q)
        | Q(Donemmynaija_display_name__icontains=q)
    )[:10]
    data = [
        {
            "username": p.Donemmynaija_username,
            "display_name": p.Donemmynaija_display_name,
            "verified": p.Donemmynaija_verification_tier == "full_blue",
        }
        for p in profiles
    ]
    return JsonResponse({"artists": data})


@require_POST
def Donemmynaija_api_play_view(request, track_id):
    track = get_object_or_404(
        Donemmynaija_Track.objects.select_related("Donemmynaija_artist"), pk=track_id
    )
    track.record_play()

    if track.Donemmynaija_plays in PLAY_MILESTONES:
        notify_profile(
            recipient_profile=track.Donemmynaija_artist,
            kind=Donemmynaija_Notification.Kind.MILESTONE,
            title=f"“{track.Donemmynaija_title}” hit {track.Donemmynaija_plays:,} plays",
            message="Milestone reached on Donemmynaija Music.",
            target_url=reverse("Donemmynaija_artist_dashboard"),
            track=track,
            channel=Donemmynaija_Notification.Channel.DIRECT,
        )

    return JsonResponse({"Donemmynaija_plays": track.Donemmynaija_plays})


@login_required
@require_GET
def Donemmynaija_api_notifications_view(request):
    qs = (
        Donemmynaija_Notification.objects.filter(Donemmynaija_recipient=request.user)
        .select_related("Donemmynaija_actor", "Donemmynaija_track")[:30]
    )

    def serialize(n):
        actor = n.Donemmynaija_actor
        avatar_url = ""
        if actor and actor.Donemmynaija_avatar:
            avatar_url = actor.Donemmynaija_avatar.url
        return {
            "id": n.id,
            "kind": n.Donemmynaija_kind,
            "channel": n.Donemmynaija_channel,
            "title": n.Donemmynaija_title,
            "message": n.Donemmynaija_message,
            "target_url": n.Donemmynaija_target_url,
            "is_read": n.Donemmynaija_is_read,
            "actor": actor.Donemmynaija_username if actor else "donemmynaija",
            "avatar_url": avatar_url,
            "created_at": n.Donemmynaija_created_at.strftime("%b %d, %H:%M"),
        }

    items = [serialize(n) for n in qs]
    unread = Donemmynaija_Notification.objects.filter(
        Donemmynaija_recipient=request.user,
        Donemmynaija_is_read=False,
    ).count()
    return JsonResponse({
        "unread_count": unread,
        "direct": [x for x in items if x["channel"] == "direct"],
        "circle": [x for x in items if x["channel"] == "circle"],
    })


@login_required
@require_POST
def Donemmynaija_api_notifications_read_view(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except ValueError:
        payload = {}

    qs = Donemmynaija_Notification.objects.filter(
        Donemmynaija_recipient=request.user,
        Donemmynaija_is_read=False,
    )
    if payload.get("all"):
        qs.update(Donemmynaija_is_read=True)
    elif payload.get("id"):
        qs.filter(id=payload["id"]).update(Donemmynaija_is_read=True)

    unread = Donemmynaija_Notification.objects.filter(
        Donemmynaija_recipient=request.user,
        Donemmynaija_is_read=False,
    ).count()
    return JsonResponse({"ok": True, "unread_count": unread})