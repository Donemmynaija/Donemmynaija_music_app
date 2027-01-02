from django.db import transaction

from .models import (
    Donemmynaija_Follow,
    Donemmynaija_Notification,
    Donemmynaija_Profile,
)


def notify_profile(
    recipient_profile: Donemmynaija_Profile,
    kind: str,
    title: str,
    message: str = "",
    target_url: str = "/",
    actor_profile: Donemmynaija_Profile | None = None,
    track=None,
    channel: str = Donemmynaija_Notification.Channel.DIRECT,
):
    if not recipient_profile or not recipient_profile.Donemmynaija_user_id:
        return None
    if actor_profile and actor_profile.pk == recipient_profile.pk:
        return None
    return Donemmynaija_Notification.objects.create(
        Donemmynaija_recipient=recipient_profile.Donemmynaija_user,
        Donemmynaija_actor=actor_profile,
        Donemmynaija_track=track,
        Donemmynaija_kind=kind,
        Donemmynaija_channel=channel,
        Donemmynaija_title=title[:140],
        Donemmynaija_message=message[:280],
        Donemmynaija_target_url=target_url or "/",
    )


def fanout_release_notifications(
    artist_profile: Donemmynaija_Profile,
    track_title: str,
    target_url: str,
    track=None,
):
    follower_links = (
        Donemmynaija_Follow.objects.filter(Donemmynaija_artist=artist_profile)
        .select_related("Donemmynaija_follower__Donemmynaija_user")
    )
    with transaction.atomic():
        rows = [
            Donemmynaija_Notification(
                Donemmynaija_recipient=link.Donemmynaija_follower.Donemmynaija_user,
                Donemmynaija_actor=artist_profile,
                Donemmynaija_track=track,
                Donemmynaija_kind=Donemmynaija_Notification.Kind.FOLLOWING_RELEASE,
                Donemmynaija_channel=Donemmynaija_Notification.Channel.CIRCLE,
                Donemmynaija_title=f"@{artist_profile.Donemmynaija_username} dropped “{track_title}”",
                Donemmynaija_message="Tap to stream or save to your library.",
                Donemmynaija_target_url=target_url,
            )
            for link in follower_links
            if link.Donemmynaija_follower.Donemmynaija_user_id != artist_profile.Donemmynaija_user_id
        ]
        if rows:
            Donemmynaija_Notification.objects.bulk_create(rows, ignore_conflicts=True)