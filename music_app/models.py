import re
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from .emails import (
    Donemmynaija_send_featured_tag_email,
    Donemmynaija_send_milestone_email,
)


def Donemmynaija_parse_featured_names(raw_text):
    if not raw_text:
        return []
    cleaned = re.sub(r"\s*&\s*|\s+and\s+", ",", raw_text, flags=re.IGNORECASE)
    parts = [p.strip().lstrip("@") for p in cleaned.split(",")]
    seen = []
    for p in parts:
        if p and p.lower() not in {x.lower() for x in seen}:
            seen.append(p)
    return seen


def Donemmynaija_format_featured(names):
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} & {names[-1]}"


def Donemmynaija_resolve_featured_users_and_text(raw_text):
    names = Donemmynaija_parse_featured_names(raw_text)
    if not names:
        return [], [], ""

    User = get_user_model()
    matched_ids = []
    matched_users = []
    formatted = []

    for name in names:
        low = name.lower()
        user = User.objects.filter(username__iexact=low).first()
        if not user:
            for candidate in User.objects.select_related("Donemmynaija_profile").only(
                "id",
                "username",
                "email",
                "first_name",
                "last_name",
                "Donemmynaija_profile__Donemmynaija_stage_name",
                "Donemmynaija_profile__Donemmynaija_email",
            ):
                profile = getattr(candidate, "Donemmynaija_profile", None)
                stage = (
                    profile.Donemmynaija_stage_name.strip().lower()
                    if profile and profile.Donemmynaija_stage_name
                    else ""
                )
                full_name = f"{candidate.first_name} {candidate.last_name}".strip().lower()
                if low in {
                    candidate.username.lower(),
                    candidate.first_name.lower(),
                    candidate.last_name.lower(),
                    full_name,
                    stage,
                } and low:
                    user = candidate
                    break

        if user:
            if user.pk not in matched_ids:
                matched_ids.append(user.pk)
                matched_users.append(user)
            profile = getattr(user, "Donemmynaija_profile", None)
            display = (
                profile.Donemmynaija_stage_name.strip()
                if profile and profile.Donemmynaija_stage_name.strip()
                else (f"{user.first_name} {user.last_name}".strip() or user.username)
            )
            formatted.append(display)
        else:
            formatted.append(name)

    return matched_ids, matched_users, Donemmynaija_format_featured(formatted)


class Donemmynaija_Profile(models.Model):
    Donemmynaija_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="Donemmynaija_profile",
    )
    Donemmynaija_email = models.EmailField(blank=True, default="")
    Donemmynaija_stage_name = models.CharField(max_length=120, blank=True, default="")
    Donemmynaija_bio = models.TextField(blank=True, default="")
    Donemmynaija_avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    Donemmynaija_banner = models.ImageField(upload_to="banners/", blank=True, null=True)
    Donemmynaija_followers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="Donemmynaija_following",
    )

    @property
    def Donemmynaija_display_name(self):
        return self.Donemmynaija_stage_name.strip() or self.Donemmynaija_user.username

    @property
    def Donemmynaija_initials(self):
        name = self.Donemmynaija_display_name
        return name[:2].upper() if name else "DM"

    def __str__(self):
        return f"Profile: {self.Donemmynaija_display_name}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def Donemmynaija_create_user_profile(sender, instance, created, **kwargs):
    if created:
        Donemmynaija_Profile.objects.get_or_create(
            Donemmynaija_user=instance,
            defaults={"Donemmynaija_email": instance.email or ""},
        )


class Donemmynaija_Genre(models.Model):
    Donemmynaija_name = models.CharField(max_length=80, unique=True)
    Donemmynaija_slug = models.SlugField(max_length=90, unique=True)

    class Meta:
        ordering = ["Donemmynaija_name"]

    def __str__(self):
        return self.Donemmynaija_name


class Donemmynaija_Album(models.Model):
    Donemmynaija_uploader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_albums",
    )
    Donemmynaija_title = models.CharField(max_length=160)
    Donemmynaija_artist = models.CharField(max_length=120)
    Donemmynaija_genre = models.ForeignKey(
        Donemmynaija_Genre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="albums",
    )
    Donemmynaija_cover = models.ImageField(upload_to="covers/", blank=True, null=True)
    Donemmynaija_featured_summary = models.CharField(max_length=400, blank=True, default="")
    Donemmynaija_last_notified_milestone = models.PositiveBigIntegerField(default=0)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_created_at"]

    def Donemmynaija_refresh_featured_summary(self):
        names = []
        for track in self.tracks.order_by("Donemmynaija_track_number", "id"):
            for n in Donemmynaija_parse_featured_names(track.Donemmynaija_featured_raw):
                if n.lower() not in {x.lower() for x in names}:
                    names.append(n)
        summary = Donemmynaija_format_featured(names)
        if summary != self.Donemmynaija_featured_summary:
            Donemmynaija_Album.objects.filter(pk=self.pk).update(
                Donemmynaija_featured_summary=summary
            )
            self.Donemmynaija_featured_summary = summary
        return summary

    def Donemmynaija_check_album_milestone(self):
        total_plays = sum(t.Donemmynaija_plays for t in self.tracks.all())
        milestone = (total_plays // 500) * 500
        if milestone >= 500 and milestone > self.Donemmynaija_last_notified_milestone:
            Donemmynaija_Album.objects.filter(pk=self.pk).update(
                Donemmynaija_last_notified_milestone=milestone
            )
            self.Donemmynaija_last_notified_milestone = milestone
            if self.Donemmynaija_uploader:
                Donemmynaija_send_milestone_email(
                    self.Donemmynaija_uploader,
                    f"{self.Donemmynaija_title} (EP/Album)",
                    total_plays,
                    milestone,
                )

    def __str__(self):
        feat = f" feat. {self.Donemmynaija_featured_summary}" if self.Donemmynaija_featured_summary else ""
        return f"{self.Donemmynaija_title} — {self.Donemmynaija_artist}{feat}"


class Donemmynaija_Track(models.Model):
    UPLOAD_TYPES = [
        ("song", "Song"),
        ("album", "Album / EP Track"),
        ("non_musical", "Non-Musical"),
    ]

    Donemmynaija_uploader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="Donemmynaija_tracks",
    )
    Donemmynaija_upload_type = models.CharField(
        max_length=20,
        choices=UPLOAD_TYPES,
        default="song",
    )
    Donemmynaija_title = models.CharField(max_length=160)
    Donemmynaija_artist = models.CharField(max_length=120)
    Donemmynaija_produced_by = models.CharField(max_length=180, blank=True, default="")
    Donemmynaija_track_number = models.PositiveIntegerField(default=1)
    Donemmynaija_featured_raw = models.CharField(max_length=300, blank=True, default="")
    Donemmynaija_featured_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="Donemmynaija_featured_tracks",
    )
    Donemmynaija_verified = models.BooleanField(default=False)
    Donemmynaija_genre = models.ForeignKey(
        Donemmynaija_Genre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracks",
    )
    Donemmynaija_album = models.ForeignKey(
        Donemmynaija_Album,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracks",
    )
    Donemmynaija_cover = models.ImageField(upload_to="covers/", blank=True, null=True)
    Donemmynaija_audio = models.FileField(upload_to="audio/")
    Donemmynaija_plays = models.PositiveBigIntegerField(default=0)
    Donemmynaija_last_notified_milestone = models.PositiveBigIntegerField(default=0)
    Donemmynaija_is_trending = models.BooleanField(default=True)
    Donemmynaija_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-Donemmynaija_plays", "-Donemmynaija_created_at"]

    @property
    def Donemmynaija_effective_cover(self):
        if self.Donemmynaija_cover:
            return self.Donemmynaija_cover
        if self.Donemmynaija_album and self.Donemmynaija_album.Donemmynaija_cover:
            return self.Donemmynaija_album.Donemmynaija_cover
        return None

    def Donemmynaija_sync_featured_tags(self, notify_users=True):
        existing_ids = set(self.Donemmynaija_featured_users.values_list("pk", flat=True))
        matched_ids, matched_users, formatted_text = Donemmynaija_resolve_featured_users_and_text(
            self.Donemmynaija_featured_raw
        )
        self.Donemmynaija_featured_users.set(matched_ids)
        if formatted_text != self.Donemmynaija_featured_raw:
            Donemmynaija_Track.objects.filter(pk=self.pk).update(
                Donemmynaija_featured_raw=formatted_text
            )
            self.Donemmynaija_featured_raw = formatted_text

        if notify_users:
            for u in matched_users:
                if u.pk not in existing_ids and u.pk != self.Donemmynaija_uploader_id:
                    Donemmynaija_send_featured_tag_email(u, self)

        if self.Donemmynaija_album:
            self.Donemmynaija_album.Donemmynaija_refresh_featured_summary()
        return formatted_text

    def Donemmynaija_check_milestone(self):
        milestone = (self.Donemmynaija_plays // 500) * 500
        if milestone >= 500 and milestone > self.Donemmynaija_last_notified_milestone:
            Donemmynaija_Track.objects.filter(pk=self.pk).update(
                Donemmynaija_last_notified_milestone=milestone
            )
            self.Donemmynaija_last_notified_milestone = milestone
            if self.Donemmynaija_uploader:
                Donemmynaija_send_milestone_email(
                    self.Donemmynaija_uploader,
                    self.Donemmynaija_title,
                    self.Donemmynaija_plays,
                    milestone,
                )
        if self.Donemmynaija_album:
            self.Donemmynaija_album.Donemmynaija_check_album_milestone()

    @property
    def Donemmynaija_featured_display(self):
        if self.Donemmynaija_featured_raw:
            return self.Donemmynaija_featured_raw
        users = list(self.Donemmynaija_featured_users.all())
        if not users:
            return ""
        names = [f"{u.first_name} {u.last_name}".strip() or u.username for u in users]
        return Donemmynaija_format_featured(names)

    def __str__(self):
        feat = f" feat. {self.Donemmynaija_featured_display}" if self.Donemmynaija_featured_display else ""
        return f"{self.Donemmynaija_title} by {self.Donemmynaija_artist}{feat}"