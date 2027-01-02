from .models import Donemmynaija_Notification, Donemmynaija_Profile


def Donemmynaija_profile_context(request):
    if not request.user.is_authenticated:
        return {"Donemmynaija_profile": None}
    profile = Donemmynaija_Profile.objects.filter(Donemmynaija_user=request.user).first()
    return {"Donemmynaija_profile": profile}


def Donemmynaija_notifications_context(request):
    if not request.user.is_authenticated:
        return {
            "Donemmynaija_unread_notif_count": 0,
            "Donemmynaija_recent_notifications": [],
        }
    qs = (
        Donemmynaija_Notification.objects.filter(Donemmynaija_recipient=request.user)
        .select_related("Donemmynaija_actor", "Donemmynaija_track")
    )
    return {
        "Donemmynaija_unread_notif_count": qs.filter(Donemmynaija_is_read=False).count(),
        "Donemmynaija_recent_notifications": list(qs[:20]),
    }