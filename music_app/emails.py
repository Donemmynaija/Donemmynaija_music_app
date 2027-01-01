from django.conf import settings
from django.core.mail import send_mail

FROM_EMAIL = getattr(
    settings,
    "DEFAULT_FROM_EMAIL",
    "Donemmynaija Music <music@donemmynaijamusic.com>",
)


def Donemmynaija_user_email(user):
    if not user:
        return ""
    profile = getattr(user, "Donemmynaija_profile", None)
    email = (user.email or "").strip()
    if not email and profile:
        email = (profile.Donemmynaija_email or "").strip()
    return email


def Donemmynaija_send_email(recipient, subject, message):
    recipient = (recipient or "").strip()
    if not recipient:
        return False
    send_mail(
        subject=subject,
        message=message,
        from_email=FROM_EMAIL,
        recipient_list=[recipient],
        fail_silently=True,
    )
    return True


def Donemmynaija_send_welcome_email(user):
    email = Donemmynaija_user_email(user)
    subject = "Welcome to Donemmynaija Music!"
    body = (
        f"Hi @{user.username},\n\n"
        "Welcome to Donemmynaija Music. Your account is now active.\n"
        "You can upload singles, multi-track EPs/Albums, tag featured artists, "
        "and track your 500-play milestones from your Artist Dashboard.\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_signin_email(user, client_ip=""):
    email = Donemmynaija_user_email(user)
    ip_line = f"IP Address: {client_ip}\n" if client_ip else ""
    subject = "New Sign-In Alert — Donemmynaija Music"
    body = (
        f"Hi @{user.username},\n\n"
        "We noticed a sign-in to your Donemmynaija Music account.\n"
        f"{ip_line}"
        "If this was not you, please reset your password immediately.\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_track_upload_email(track):
    email = Donemmynaija_user_email(track.Donemmynaija_uploader)
    feat = (
        f" feat. {track.Donemmynaija_featured_display}"
        if track.Donemmynaija_featured_display
        else ""
    )
    prod = f"\nProduced by: {track.Donemmynaija_produced_by}" if track.Donemmynaija_produced_by else ""
    subject = f"Published: {track.Donemmynaija_title} — Donemmynaija Music"
    body = (
        f"Hi {track.Donemmynaija_artist},\n\n"
        f"Your {track.get_Donemmynaija_upload_type_display().lower()} is now live:\n"
        f"Title: {track.Donemmynaija_title}{feat}{prod}\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_album_upload_email(album, track_count):
    email = Donemmynaija_user_email(album.Donemmynaija_uploader)
    feat = (
        f"\nOverall Featuring: {album.Donemmynaija_featured_summary}"
        if album.Donemmynaija_featured_summary
        else ""
    )
    subject = f"EP/Album Published: {album.Donemmynaija_title} — Donemmynaija Music"
    body = (
        f"Hi {album.Donemmynaija_artist},\n\n"
        f"Your EP/Album '{album.Donemmynaija_title}' is now live with {track_count} tracks."
        f"{feat}\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_follower_email(creator_user, follower_user):
    email = Donemmynaija_user_email(creator_user)
    follower_profile = getattr(follower_user, "Donemmynaija_profile", None)
    follower_name = (
        follower_profile.Donemmynaija_display_name
        if follower_profile
        else follower_user.username
    )
    subject = f"New Follower: {follower_name} — Donemmynaija Music"
    body = (
        f"Hi @{creator_user.username},\n\n"
        f"{follower_name} (@{follower_user.username}) just followed your Donemmynaija Music profile.\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_milestone_email(user, item_title, plays, milestone):
    email = Donemmynaija_user_email(user)
    subject = f"{milestone:,} Plays Milestone: {item_title} — Donemmynaija Music"
    body = (
        f"Hi @{user.username},\n\n"
        f"Congratulations! '{item_title}' has crossed {milestone:,} plays "
        f"(currently at {plays:,} total plays).\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)


def Donemmynaija_send_featured_tag_email(featured_user, track):
    email = Donemmynaija_user_email(featured_user)
    album_note = (
        f" on the EP/Album '{track.Donemmynaija_album.Donemmynaija_title}'"
        if track.Donemmynaija_album
        else ""
    )
    subject = f"You Were Featured on '{track.Donemmynaija_title}' — Donemmynaija Music"
    body = (
        f"Hi @{featured_user.username},\n\n"
        f"{track.Donemmynaija_artist} tagged you as a featured artist on "
        f"'{track.Donemmynaija_title}'{album_note}.\n\n"
        "— Donemmynaija Music Team (music@donemmynaijamusic.com)"
    )
    return Donemmynaija_send_email(email, subject, body)