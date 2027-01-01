from django.contrib.auth.forms import UserCreationForm
from .models import Donemmynaija_Profile


def Donemmynaija_profile_context(request):
    Donemmynaija_profile = None
    if request.user.is_authenticated:
        Donemmynaija_profile, _ = Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=request.user,
            defaults={"Donemmynaija_email": request.user.email or ""},
        )
    return {
        "Donemmynaija_profile": Donemmynaija_profile,
        "Donemmynaija_signup_form": UserCreationForm(),
    }