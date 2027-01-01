import re
from urllib.parse import urlparse

from django import forms
from django.contrib.auth.models import User

from .models import Donemmynaija_BlacklistedIdentity, Donemmynaija_Profile

LOWERCASE_USERNAME_RE = re.compile(r"^[a-z]+$")


def extract_social_handle(url_or_handle: str) -> str:
    raw = (url_or_handle or "").strip()
    if not raw:
        return ""
    if "://" not in raw and "/" not in raw:
        return raw.lstrip("@").lower()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    parsed = urlparse(raw)
    segments = [
        p.strip().lstrip("@").lower()
        for p in parsed.path.split("/")
        if p.strip()
    ]
    if not segments:
        return ""
    if segments[0] in {"pg", "people", "pages"} and len(segments) >= 2:
        return segments[1]
    if segments[0] == "profile.php":
        return ""
    return segments[0]


class Donemmynaija_SignupForm(forms.Form):
    username = forms.CharField(
        max_length=60,
        label="Username (lowercase letters only)",
        help_text="Example: wizkid (letters a-z only, unique across the platform).",
    )
    email = forms.EmailField(label="Email or Gmail Address")
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")

    def clean_username(self):
        raw = (self.cleaned_data.get("username") or "").strip()
        if not LOWERCASE_USERNAME_RE.match(raw):
            raise forms.ValidationError(
                "Username must use lowercase letters only (a-z), with no uppercase, numbers, or symbols."
            )
        if Donemmynaija_BlacklistedIdentity.objects.filter(
            Donemmynaija_username__iexact=raw
        ).exists():
            raise forms.ValidationError(
                "This username belonged to a deactivated account and cannot be used again."
            )
        if (
            User.objects.filter(username__iexact=raw).exists()
            or Donemmynaija_Profile.objects.filter(
                Donemmynaija_username__iexact=raw
            ).exists()
        ):
            raise forms.ValidationError(
                f"The username '{raw}' is already taken and cannot be used by anyone else."
            )
        return raw

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if Donemmynaija_BlacklistedIdentity.objects.filter(
            Donemmynaija_email__iexact=email
        ).exists():
            raise forms.ValidationError(
                "This email address belonged to a deactivated account and cannot be used again."
            )
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        return cleaned


class Donemmynaija_MonetizationVerificationForm(forms.Form):
    instagram_url = forms.URLField(label="Instagram Profile Link")
    facebook_url = forms.URLField(label="Facebook Page Link")
    tiktok_url = forms.URLField(label="TikTok Profile Link")
    x_url = forms.URLField(label="X (Twitter) Profile Link")

    def __init__(self, *args, profile: Donemmynaija_Profile, **kwargs):
        self.profile = profile
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        expected = self.profile.Donemmynaija_username
        platforms = {
            "instagram_url": "Instagram",
            "facebook_url": "Facebook",
            "tiktok_url": "TikTok",
            "x_url": "X",
        }
        mismatches = []
        for field_name, label in platforms.items():
            handle = extract_social_handle(cleaned.get(field_name, ""))
            if handle != expected:
                mismatches.append(f"{label} ('{handle or 'missing'}')")

        if mismatches:
            raise forms.ValidationError(
                f"All profile links must match your username '@{expected}'. Mismatched: {', '.join(mismatches)}."
            )
        return cleaned