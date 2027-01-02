import re
from datetime import timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import F, Sum
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.utils.text import slugify

LOWERCASE_USERNAME_REGEX = r"^[a-z]+$"
LOWERCASE_USERNAME_VALIDATOR = RegexValidator(
    regex=LOWERCASE_USERNAME_REGEX,
    message="Username must contain lowercase letters only (a-z), no numbers, spaces, or symbols.",
)

RESERVED_HANDLES = {
    "admin",
    "administrator",
    "support",
    "help",
    "api",
    "discover",
    "charts",
    "upload",
    "profile",
    "dashboard",
    "service",
    "signin",
    "signup",
    "signout",
    "login",
    "logout",
    "monetization",
    "verify",
    "verification",
    "donemmynaija",
    "donemmynaijamusic",
    "static",
    "media",
}


def normalize_lowercase_handle(value: str) -> str:
    return (value or "").strip().lstrip("@").lower()


def validate_lowercase_handle(value: str) -> str:
    cleaned = normalize_lowercase_handle(value)
    if not re.match(LOWERCASE_USERNAME_REGEX, cleaned):
        raise ValidationError(
            "Username/handle must contain lowercase letters only (a-z)."
        )
    if cleaned in RESERVED_HANDLES:
        raise ValidationError(f"The handle '{cleaned}' is reserved.")
    return cleaned


def extract_social_handle(url_or_handle: str) -> str:
    raw = (url_or_handle or "").strip()
    if not raw:
        return ""
    if "://" not in raw and "/" not in raw:
        return normalize_lowercase_handle(raw)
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


class Donemmynaija_ReservedHandle(models.Model):
    Donemmynaija_handle = models.CharField(
        max_length=60,
        unique=True,
        validators=[LOWERCASE_USERNAME_VALIDATOR],
    )
    Donemmynaija_owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_reserved_handles",
    )
    Donemmynaija_reason = models.CharField(max_length=120, default="account_username")
    Donemmynaija_is_active = models.BooleanField(default=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["Donemmynaija_handle"]

    def save(self, *args, **kwargs):
        self.Donemmynaija_handle = validate_lowercase_handle(self.Donemmynaija_handle)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"@{self.Donemmynaija_handle}"


class Donemmynaija_BlacklistedIdentity(models.Model):
    Donemmynaija_username = models.CharField(max_length=60, unique=True, db_index=True)
    Donemmynaija_email = models.EmailField(unique=True, db_index=True)
    Donemmynaija_reason = models.CharField(max_length=160, default="user_deactivated")
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    def __str__(self):
        return f"@{self.Donemmynaija_username} | {self.Donemmynaija_email}"


class Donemmynaija_EmailChangeRequest(models.Model):
    Donemmynaija_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_email_change_requests",
    )
    Donemmynaija_old_email = models.EmailField()
    Donemmynaija_new_email = models.EmailField()
    Donemmynaija_code_hash = models.CharField(max_length=128)
    Donemmynaija_attempts = models.PositiveSmallIntegerField(default=0)
    Donemmynaija_max_attempts = models.PositiveSmallIntegerField(default=5)
    Donemmynaija_expires_at = models.DateTimeField()
    Donemmynaija_is_used = models.BooleanField(default=False)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    @property
    def is_expired(self):
        return timezone.now() >= self.Donemmynaija_expires_at

    def __str__(self):
        return f"{self.Donemmynaija_user} -> {self.Donemmynaija_new_email}"


class Donemmynaija_Profile(models.Model):
    MONETIZATION_MIN_SONGS = 2
    MONETIZATION_MIN_FOLLOWERS = 5000
    MONETIZATION_MIN_PLAYS = 200000
    MAX_VERIFICATION_ATTEMPTS = 3
    COOLDOWN_DAYS = 90

    class VerificationTier(models.TextChoices):
        LIGHT = "light", "Light Verification Mark"
        FULL_BLUE = "full_blue", "Full Blue Monetization Mark"

    class MonetizationStatus(models.TextChoices):
        NOT_APPLIED = "not_applied", "Not Applied"
        PENDING = "pending", "Pending Review"
        APPROVED = "approved", "Approved & Monetized"
        REJECTED = "rejected", "Rejected"
        BLOCKED = "blocked", "Blocked (3-Month Cooldown)"

    Donemmynaija_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_profile",
    )
    Donemmynaija_username = models.CharField(
        max_length=60,
        unique=True,
        validators=[LOWERCASE_USERNAME_VALIDATOR],
    )
    Donemmynaija_stage_name = models.CharField(
        max_length=60,
        blank=True,
        validators=[LOWERCASE_USERNAME_VALIDATOR],
    )
    Donemmynaija_display_name = models.CharField(max_length=120, blank=True)
    Donemmynaija_email = models.EmailField(blank=True)
    Donemmynaija_bio = models.TextField(blank=True)
    Donemmynaija_country = models.CharField(max_length=80, default="Nigeria")
    Donemmynaija_city = models.CharField(max_length=80, default="Lagos")
    Donemmynaija_primary_genre = models.CharField(max_length=60, default="Afrobeats")
    Donemmynaija_avatar = models.ImageField(
        upload_to="donemmynaija_avatars/",
        blank=True,
        null=True,
    )
    Donemmynaija_banner = models.ImageField(
        upload_to="donemmynaija_banners/",
        blank=True,
        null=True,
    )

    Donemmynaija_instagram_url = models.URLField(blank=True)
    Donemmynaija_facebook_url = models.URLField(blank=True)
    Donemmynaija_tiktok_url = models.URLField(blank=True)
    Donemmynaija_x_url = models.URLField(blank=True)

    Donemmynaija_instagram_handle = models.CharField(max_length=60, blank=True)
    Donemmynaija_facebook_handle = models.CharField(max_length=60, blank=True)
    Donemmynaija_tiktok_handle = models.CharField(max_length=60, blank=True)
    Donemmynaija_x_handle = models.CharField(max_length=60, blank=True)

    Donemmynaija_followers_count = models.PositiveIntegerField(default=0)
    Donemmynaija_following_count = models.PositiveIntegerField(default=0)
    Donemmynaija_total_plays = models.PositiveIntegerField(default=0)
    Donemmynaija_estimated_revenue_usd = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )
    Donemmynaija_payoneer_email = models.EmailField(blank=True)

    Donemmynaija_has_light_mark = models.BooleanField(default=True)
    Donemmynaija_is_blue_verified = models.BooleanField(default=False)
    Donemmynaija_monetization_enabled = models.BooleanField(default=False)
    Donemmynaija_monetization_status = models.CharField(
        max_length=20,
        choices=MonetizationStatus.choices,
        default=MonetizationStatus.NOT_APPLIED,
    )
    Donemmynaija_verified_at = models.DateTimeField(blank=True, null=True)

    Donemmynaija_failed_attempts = models.PositiveSmallIntegerField(default=0)
    Donemmynaija_blocked_until = models.DateTimeField(blank=True, null=True)
    Donemmynaija_last_review_note = models.CharField(max_length=255, blank=True)

    Donemmynaija_is_deactivated = models.BooleanField(default=False)
    Donemmynaija_deactivated_at = models.DateTimeField(blank=True, null=True)

    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)
    Donemmynaija_updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-Donemmynaija_total_plays", "Donemmynaija_username"]

    def clean(self):
        self.Donemmynaija_username = validate_lowercase_handle(self.Donemmynaija_username)
        if self.Donemmynaija_stage_name:
            self.Donemmynaija_stage_name = validate_lowercase_handle(self.Donemmynaija_stage_name)
        else:
            self.Donemmynaija_stage_name = self.Donemmynaija_username

    def save(self, *args, **kwargs):
        self.Donemmynaija_username = normalize_lowercase_handle(self.Donemmynaija_username)
        self.Donemmynaija_stage_name = (
            normalize_lowercase_handle(self.Donemmynaija_stage_name)
            or self.Donemmynaija_username
        )
        if not self.Donemmynaija_display_name:
            self.Donemmynaija_display_name = self.Donemmynaija_username
        self.Donemmynaija_instagram_handle = extract_social_handle(self.Donemmynaija_instagram_url)
        self.Donemmynaija_facebook_handle = extract_social_handle(self.Donemmynaija_facebook_url)
        self.Donemmynaija_tiktok_handle = extract_social_handle(self.Donemmynaija_tiktok_url)
        self.Donemmynaija_x_handle = extract_social_handle(self.Donemmynaija_x_url)
        self.Donemmynaija_has_light_mark = True
        super().save(*args, **kwargs)
        Donemmynaija_ReservedHandle.objects.get_or_create(
            Donemmynaija_handle=self.Donemmynaija_username,
            defaults={
                "Donemmynaija_owner_user": self.Donemmynaija_user,
                "Donemmynaija_reason": "profile_username",
            },
        )

    @property
    def Donemmynaija_initials(self):
        source = self.Donemmynaija_display_name or self.Donemmynaija_username or "DM"
        parts = [p for p in source.split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return source[:2].upper()

    @property
    def Donemmynaija_songs_count(self):
        return self.Donemmynaija_tracks.filter(Donemmynaija_is_album_track=False).count()

    @property
    def Donemmynaija_is_blocked(self):
        return bool(
            self.Donemmynaija_blocked_until
            and timezone.now() < self.Donemmynaija_blocked_until
        )

    @property
    def Donemmynaija_remaining_attempts(self):
        return max(0, self.MAX_VERIFICATION_ATTEMPTS - self.Donemmynaija_failed_attempts)

    @property
    def Donemmynaija_verification_tier(self):
        if self.Donemmynaija_is_blue_verified and self.Donemmynaija_monetization_enabled:
            return self.VerificationTier.FULL_BLUE
        return self.VerificationTier.LIGHT

    def social_handles_match(self) -> tuple[bool, list[str]]:
        expected = self.Donemmynaija_username
        checks = {
            "Instagram": self.Donemmynaija_instagram_handle,
            "Facebook": self.Donemmynaija_facebook_handle,
            "TikTok": self.Donemmynaija_tiktok_handle,
            "X": self.Donemmynaija_x_handle,
        }
        mismatches = [
            f"{label} ('{handle or 'missing'}')"
            for label, handle in checks.items()
            if handle != expected
        ]
        return (len(mismatches) == 0, mismatches)

    def monetization_eligibility_report(self) -> dict:
        handles_ok, mismatches = self.social_handles_match()
        songs_count = self.Donemmynaija_songs_count
        followers_count = self.Donemmynaija_followers_count
        plays_count = self.Donemmynaija_total_plays

        songs_ok = songs_count >= self.MONETIZATION_MIN_SONGS
        followers_ok = followers_count >= self.MONETIZATION_MIN_FOLLOWERS
        plays_ok = plays_count >= self.MONETIZATION_MIN_PLAYS

        return {
            "handles_ok": handles_ok,
            "mismatches": mismatches,
            "songs_ok": songs_ok,
            "songs_count": songs_count,
            "songs_required": self.MONETIZATION_MIN_SONGS,
            "followers_ok": followers_ok,
            "followers_count": followers_count,
            "followers_required": self.MONETIZATION_MIN_FOLLOWERS,
            "plays_ok": plays_ok,
            "plays_count": plays_count,
            "plays_required": self.MONETIZATION_MIN_PLAYS,
            "is_blocked": self.Donemmynaija_is_blocked,
            "blocked_until": self.Donemmynaija_blocked_until,
            "failed_attempts": self.Donemmynaija_failed_attempts,
            "remaining_attempts": self.Donemmynaija_remaining_attempts,
            "eligible": handles_ok and songs_ok and followers_ok and plays_ok,
        }

    def evaluate_monetization_verification(
        self,
        instagram_url: str,
        facebook_url: str,
        tiktok_url: str,
        x_url: str,
    ) -> tuple[bool, str]:
        if self.Donemmynaija_is_blocked:
            msg = (
                f"Reapplication blocked until {self.Donemmynaija_blocked_until:%Y-%m-%d} "
                "after 3 failed verification attempts."
            )
            self.Donemmynaija_monetization_status = self.MonetizationStatus.BLOCKED
            self.Donemmynaija_last_review_note = msg
            self.save(update_fields=["Donemmynaija_monetization_status", "Donemmynaija_last_review_note"])
            return False, msg

        self.Donemmynaija_instagram_url = (instagram_url or "").strip()
        self.Donemmynaija_facebook_url = (facebook_url or "").strip()
        self.Donemmynaija_tiktok_url = (tiktok_url or "").strip()
        self.Donemmynaija_x_url = (x_url or "").strip()
        self.save()

        report = self.monetization_eligibility_report()
        application = Donemmynaija_MonetizationApplication.objects.create(
            Donemmynaija_artist=self,
            Donemmynaija_instagram_url=self.Donemmynaija_instagram_url,
            Donemmynaija_facebook_url=self.Donemmynaija_facebook_url,
            Donemmynaija_tiktok_url=self.Donemmynaija_tiktok_url,
            Donemmynaija_x_url=self.Donemmynaija_x_url,
            Donemmynaija_songs_snapshot=report["songs_count"],
            Donemmynaija_followers_snapshot=report["followers_count"],
            Donemmynaija_plays_snapshot=report["plays_count"],
        )

        if report["eligible"]:
            now = timezone.now()
            self.Donemmynaija_is_blue_verified = True
            self.Donemmynaija_monetization_enabled = True
            self.Donemmynaija_monetization_status = self.MonetizationStatus.APPROVED
            self.Donemmynaija_verified_at = now
            self.Donemmynaija_failed_attempts = 0
            self.Donemmynaija_blocked_until = None
            self.Donemmynaija_last_review_note = "Verified matching handles and met stream thresholds."
            self.save()

            application.Donemmynaija_status = Donemmynaija_MonetizationApplication.Status.APPROVED
            application.Donemmynaija_reviewed_at = now
            application.Donemmynaija_reason = self.Donemmynaija_last_review_note
            application.save()
            return True, "Approved! Full blue verification mark and monetization are active."

        reasons = []
        if not report["handles_ok"]:
            reasons.append(
                f"Social links must match @{self.Donemmynaija_username} "
                f"({', '.join(report['mismatches'])})"
            )
        if not report["songs_ok"]:
            reasons.append(f"Songs: {report['songs_count']}/{report['songs_required']}")
        if not report["followers_ok"]:
            reasons.append(f"Followers: {report['followers_count']}/{report['followers_required']}")
        if not report["plays_ok"]:
            reasons.append(f"Plays: {report['plays_count']}/{report['plays_required']}")

        reason_text = "; ".join(reasons)
        self.Donemmynaija_failed_attempts += 1
        self.Donemmynaija_is_blue_verified = False
        self.Donemmynaija_monetization_enabled = False

        if self.Donemmynaija_failed_attempts >= self.MAX_VERIFICATION_ATTEMPTS:
            self.Donemmynaija_blocked_until = timezone.now() + timedelta(days=self.COOLDOWN_DAYS)
            self.Donemmynaija_monetization_status = self.MonetizationStatus.BLOCKED
            self.Donemmynaija_last_review_note = (
                f"3 failed attempts. Blocked until {self.Donemmynaija_blocked_until:%Y-%m-%d}. "
                f"Last issue: {reason_text}"
            )
            app_status = Donemmynaija_MonetizationApplication.Status.BLOCKED
        else:
            self.Donemmynaija_monetization_status = self.MonetizationStatus.REJECTED
            self.Donemmynaija_last_review_note = reason_text
            app_status = Donemmynaija_MonetizationApplication.Status.REJECTED

        self.save()
        application.Donemmynaija_status = app_status
        application.Donemmynaija_reviewed_at = timezone.now()
        application.Donemmynaija_reason = self.Donemmynaija_last_review_note
        application.save()
        return False, self.Donemmynaija_last_review_note

    def __str__(self):
        return f"@{self.Donemmynaija_username}"


class Donemmynaija_Genre(models.Model):
    Donemmynaija_name = models.CharField(max_length=60, unique=True)
    Donemmynaija_slug = models.SlugField(max_length=70, unique=True, blank=True)

    class Meta:
        ordering = ["Donemmynaija_name"]

    def save(self, *args, **kwargs):
        if not self.Donemmynaija_slug:
            self.Donemmynaija_slug = slugify(self.Donemmynaija_name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.Donemmynaija_name


class Donemmynaija_Follow(models.Model):
    Donemmynaija_follower = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_following_links",
    )
    Donemmynaija_artist = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_follower_links",
    )
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("Donemmynaija_follower", "Donemmynaija_artist")

    def __str__(self):
        return f"@{self.Donemmynaija_follower.Donemmynaija_username} -> @{self.Donemmynaija_artist.Donemmynaija_username}"


class Donemmynaija_Album(models.Model):
    Donemmynaija_artist = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_albums",
    )
    Donemmynaija_title = models.CharField(max_length=180)
    Donemmynaija_slug = models.SlugField(max_length=200, blank=True)
    Donemmynaija_genre = models.CharField(max_length=60, default="Afrobeats")
    Donemmynaija_release_type = models.CharField(max_length=20, default="EP")
    Donemmynaija_cover_file = models.ImageField(
        upload_to="donemmynaija_album_covers/",
        blank=True,
        null=True,
    )
    Donemmynaija_description = models.TextField(blank=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    def save(self, *args, **kwargs):
        if not self.Donemmynaija_slug:
            base = slugify(self.Donemmynaija_title) or "release"
            self.Donemmynaija_slug = f"{base}-{self.Donemmynaija_artist_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.Donemmynaija_title} (@{self.Donemmynaija_artist.Donemmynaija_username})"


class Donemmynaija_Track(models.Model):
    class UploadKind(models.TextChoices):
        SONG = "song", "Song"
        ALBUM_TRACK = "album_track", "Album / EP Track"
        NON_MUSICAL = "non_musical", "Non-Musical"

    Donemmynaija_artist = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_tracks",
    )
    Donemmynaija_album = models.ForeignKey(
        Donemmynaija_Album,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_tracks",
    )
    Donemmynaija_title = models.CharField(max_length=180)
    Donemmynaija_slug = models.SlugField(max_length=210, blank=True)
    Donemmynaija_kind = models.CharField(
        max_length=20,
        choices=UploadKind.choices,
        default=UploadKind.SONG,
    )
    Donemmynaija_genre = models.CharField(max_length=60, default="Afrobeats")
    Donemmynaija_featured = models.CharField(max_length=240, blank=True)
    Donemmynaija_producer = models.CharField(max_length=140, blank=True)
    Donemmynaija_audio_file = models.FileField(
        upload_to="donemmynaija_audio/",
        blank=True,
        null=True,
    )
    Donemmynaija_cover_file = models.ImageField(
        upload_to="donemmynaija_covers/",
        blank=True,
        null=True,
    )
    Donemmynaija_plays = models.PositiveIntegerField(default=0)
    Donemmynaija_likes_count = models.PositiveIntegerField(default=0)
    Donemmynaija_is_album_track = models.BooleanField(default=False)
    Donemmynaija_is_published = models.BooleanField(default=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_plays", "-Donemmynaija_created_at"]

    @property
    def Donemmynaija_effective_cover(self):
        if self.Donemmynaija_cover_file:
            return self.Donemmynaija_cover_file
        if self.Donemmynaija_album and self.Donemmynaija_album.Donemmynaija_cover_file:
            return self.Donemmynaija_album.Donemmynaija_cover_file
        return None

    def save(self, *args, **kwargs):
        if not self.Donemmynaija_slug:
            base = slugify(self.Donemmynaija_title) or "track"
            self.Donemmynaija_slug = f"{base}-{self.Donemmynaija_artist_id}"
        super().save(*args, **kwargs)

    def record_play(self):
        with transaction.atomic():
            Donemmynaija_Track.objects.filter(pk=self.pk).update(
                Donemmynaija_plays=F("Donemmynaija_plays") + 1
            )
            Donemmynaija_Profile.objects.filter(pk=self.Donemmynaija_artist_id).update(
                Donemmynaija_total_plays=F("Donemmynaija_total_plays") + 1
            )
            self.refresh_from_db(fields=["Donemmynaija_plays"])
            total = (
                Donemmynaija_Track.objects.filter(Donemmynaija_artist_id=self.Donemmynaija_artist_id)
                .aggregate(total=Sum("Donemmynaija_plays"))
                .get("total")
                or 0
            )
            artist = self.Donemmynaija_artist
            if artist.Donemmynaija_monetization_enabled:
                artist.Donemmynaija_estimated_revenue_usd = round(total * 0.003, 2)
                artist.save(update_fields=["Donemmynaija_estimated_revenue_usd"])

    def __str__(self):
        return f"{self.Donemmynaija_title} - @{self.Donemmynaija_artist.Donemmynaija_username}"


class Donemmynaija_TrackLike(models.Model):
    Donemmynaija_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_track_likes",
    )
    Donemmynaija_track = models.ForeignKey(
        Donemmynaija_Track,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_likes",
    )
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("Donemmynaija_user", "Donemmynaija_track")


class Donemmynaija_TrackComment(models.Model):
    Donemmynaija_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_comments",
    )
    Donemmynaija_track = models.ForeignKey(
        Donemmynaija_Track,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_comments",
    )
    Donemmynaija_body = models.TextField(max_length=600)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]


class Donemmynaija_Playlist(models.Model):
    Donemmynaija_owner = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_playlists",
    )
    Donemmynaija_title = models.CharField(max_length=160)
    Donemmynaija_tracks = models.ManyToManyField(
        Donemmynaija_Track,
        blank=True,
        related_name="Donemmynaija_playlists",
    )
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.Donemmynaija_title


class Donemmynaija_MonetizationApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        BLOCKED = "blocked", "Blocked"

    Donemmynaija_artist = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_monetization_applications",
    )
    Donemmynaija_instagram_url = models.URLField()
    Donemmynaija_facebook_url = models.URLField()
    Donemmynaija_tiktok_url = models.URLField()
    Donemmynaija_x_url = models.URLField()
    Donemmynaija_songs_snapshot = models.PositiveIntegerField(default=0)
    Donemmynaija_followers_snapshot = models.PositiveIntegerField(default=0)
    Donemmynaija_plays_snapshot = models.PositiveIntegerField(default=0)
    Donemmynaija_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    Donemmynaija_reason = models.CharField(max_length=255, blank=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)
    Donemmynaija_reviewed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    def __str__(self):
        return f"@{self.Donemmynaija_artist.Donemmynaija_username} ({self.Donemmynaija_status})"


class Donemmynaija_Notification(models.Model):
    class Kind(models.TextChoices):
        FOLLOW = "follow", "New Follower"
        LIKE = "like", "Track Liked"
        COMMENT = "comment", "New Comment"
        PLAYLIST = "playlist", "Added to Playlist"
        MILESTONE = "milestone", "Play Milestone"
        FOLLOWING_RELEASE = "following_release", "Followed Artist Release"
        FOLLOWER_ACTIVITY = "follower_activity", "Follower Activity"
        MONETIZATION = "monetization", "Monetization Update"
        SYSTEM = "system", "System Update"

    class Channel(models.TextChoices):
        DIRECT = "direct", "For You"
        CIRCLE = "circle", "Following & Followers"

    Donemmynaija_recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_notifications",
    )
    Donemmynaija_actor = models.ForeignKey(
        Donemmynaija_Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_acted_notifications",
    )
    Donemmynaija_track = models.ForeignKey(
        Donemmynaija_Track,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_notifications",
    )
    Donemmynaija_kind = models.CharField(
        max_length=24,
        choices=Kind.choices,
        default=Kind.SYSTEM,
    )
    Donemmynaija_channel = models.CharField(
        max_length=16,
        choices=Channel.choices,
        default=Channel.DIRECT,
    )
    Donemmynaija_title = models.CharField(max_length=140)
    Donemmynaija_message = models.CharField(max_length=280, blank=True)
    Donemmynaija_target_url = models.CharField(max_length=255, default="/")
    Donemmynaija_is_read = models.BooleanField(default=False, db_index=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    def __str__(self):
        return f"@{self.Donemmynaija_recipient.username}: {self.Donemmynaija_title}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def Donemmynaija_ensure_user_profile(sender, instance, created, **kwargs):
    if not created:
        return
    raw_handle = normalize_lowercase_handle(instance.username)
    if re.match(LOWERCASE_USERNAME_REGEX, raw_handle):
        Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=instance,
            defaults={
                "Donemmynaija_username": raw_handle,
                "Donemmynaija_stage_name": raw_handle,
                "Donemmynaija_display_name": raw_handle,
                "Donemmynaija_email": instance.email or "",
                "Donemmynaija_has_light_mark": True,
            },
        )