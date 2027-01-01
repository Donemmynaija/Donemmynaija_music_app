from .models import Donemmynaija_Profile


def Donemmynaija_profile_context(request):
    if request.user.is_authenticated:
        profile, _ = Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=request.user,
            defaults={"Donemmynaija_email": request.user.email or ""},
        )
        return {"Donemmynaija_profile": profile}
    return {"Donemmynaija_profile": None}