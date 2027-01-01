from .models import Donemmynaija_Profile


def Donemmynaija_profile_context(request):
    if request.user.is_authenticated:
        username = (request.user.username or "").strip().lower()
        profile, _ = Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=request.user,
            defaults={
                "Donemmynaija_username": username,
                "Donemmynaija_stage_name": username,
                "Donemmynaija_display_name": username,
                "Donemmynaija_email": request.user.email or "",
                "Donemmynaija_has_light_mark": True,
            },
        )
        return {"Donemmynaija_profile": profile}
    return {"Donemmynaija_profile": None}