from django.conf import settings
from django.core.mail import EmailMultiAlternatives


def _site_brand_name() -> str:
    return getattr(settings, "DONEMMYNAIJA_BRAND_NAME", "Donemmynaija Music")


def _from_email() -> str:
    return getattr(settings, "DEFAULT_FROM_EMAIL", "adeyemie90@yahoo.com")


def _resolve_recipient(user, profile) -> str:
    if profile and getattr(profile, "Donemmynaija_email", ""):
        email = profile.Donemmynaija_email.strip()
        if email:
            return email
    if user and getattr(user, "email", ""):
        return user.email.strip()
    return ""


def _verification_label(profile) -> str:
    if profile and getattr(profile, "Donemmynaija_verification_tier", "") == "full_blue":
        return "Full Blue Mark (Monetized)"
    return "Light Mark (Free Streaming)"


def _send_dual_email(
    recipient: str,
    subject: str,
    text_body: str,
    heading: str,
    paragraphs: list[str],
    highlights: list[tuple[str, str]] | None = None,
) -> bool:
    if not recipient:
        return False

    brand = _site_brand_name()
    highlight_rows_html = ""
    if highlights:
        rows = "".join(
            f"<tr>"
            f"<td style='padding:6px 10px;color:#94a3b8;border-bottom:1px solid #1e3159;'>{label}</td>"
            f"<td style='padding:6px 10px;color:#f1f5f9;font-weight:600;border-bottom:1px solid #1e3159;'>{value}</td>"
            f"</tr>"
            for label, value in highlights
        )
        highlight_rows_html = (
            f"<table style='width:100%;border-collapse:collapse;margin:14px 0;background:#080c16;border-radius:8px;'>"
            f"{rows}</table>"
        )

    body_html = "".join(
        f"<p style='margin:0 0 12px;line-height:1.55;color:#cbd5e1;'>{line}</p>"
        for line in paragraphs
    )

    html_body = (
        f"<div style='font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;"
        f"background:#080c16;color:#f1f5f9;padding:24px;'>"
        f"<div style='max-width:560px;margin:0 auto;background:#0e1629;"
        f"border:1px solid #1e3159;border-radius:14px;padding:24px;'>"
        f"<div style='font-size:12px;letter-spacing:0.08em;color:#38bdf8;font-weight:700;'>{brand.upper()}</div>"
        f"<h2 style='margin:8px 0 14px;font-size:20px;color:#ffffff;'>{heading}</h2>"
        f"{body_html}"
        f"{highlight_rows_html}"
        f"<p style='margin:18px 0 0;font-size:12px;color:#94a3b8;'>"
        f"Developed by Donemmynaija Software Development &copy; 2015&ndash;2027"
        f"</p></div></div>"
    )

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=_from_email(),
        to=[recipient],
    )
    message.attach_alternative(html_body, "text/html")
    message.send(fail_silently=True)
    return True


def send_upload_congratulations_email(
    user,
    profile,
    release_label: str,
    title: str,
    track_count: int = 1,
) -> bool:
    recipient = _resolve_recipient(user, profile)
    if not recipient:
        return False

    handle = f"@{profile.Donemmynaija_username}"
    display_name = profile.Donemmynaija_display_name or handle
    tier_label = _verification_label(profile)

    if release_label == "Album / EP":
        summary_line = f"Release: {title} ({release_label}, {track_count} track(s))"
    else:
        summary_line = f"Title: {title} ({release_label})"

    subject = f"Congratulations! Your {release_label} '{title}' is live on {_site_brand_name()}"
    text_body = (
        f"Hello {display_name},\n\n"
        f"Congratulations! Your submission has been successfully uploaded to {_site_brand_name()}.\n"
        f"{summary_line}\n"
        f"Artist Handle: {handle}\n"
        f"Verification Status: {tier_label}\n\n"
        f"Thank you for sharing your work with the community.\n\n"
        f"— {_site_brand_name()}"
    )

    return _send_dual_email(
        recipient=recipient,
        subject=subject,
        text_body=text_body,
        heading=f"Congratulations, {display_name}!",
        paragraphs=[
            f"Your {release_label} submission has been successfully uploaded and is now live on {_site_brand_name()}.",
            "Your WAV audio and 3000px x 3000px cover artwork passed validation.",
        ],
        highlights=[
            ("Title", title),
            ("Type", f"{release_label} ({track_count} track)" if release_label == "Album / EP" else release_label),
            ("Artist Handle", handle),
            ("Verification Tier", tier_label),
        ],
    )


def send_signup_welcome_email(user, profile) -> bool:
    recipient = _resolve_recipient(user, profile)
    if not recipient:
        return False

    handle = f"@{profile.Donemmynaija_username}"
    subject = f"Welcome to {_site_brand_name()}, {handle}"
    text_body = (
        f"Hello {handle},\n\n"
        f"Your {_site_brand_name()} account is ready.\n"
        f"You start with the Light Verification Mark for free streaming and uploads.\n"
        f"Full Blue Mark monetization is optional inside your Artist Dashboard.\n\n"
        f"— {_site_brand_name()}"
    )

    return _send_dual_email(
        recipient=recipient,
        subject=subject,
        text_body=text_body,
        heading="Welcome to Donemmynaija Music",
        paragraphs=[
            f"Your handle {handle} is permanently reserved under your account.",
            "You can stream immediately with the Light Mark, or apply for monetization later in Artist Dashboard.",
        ],
        highlights=[
            ("Handle", handle),
            ("Initial Mark", "Light Mark (Free Streaming)"),
        ],
    )


def send_verification_status_email(user, profile, approved: bool, reason: str) -> bool:
    recipient = _resolve_recipient(user, profile)
    if not recipient:
        return False

    handle = f"@{profile.Donemmynaija_username}"
    if approved:
        subject = f"Approved! Full Blue Mark & Monetization Active ({handle})"
        heading = "Monetization & Full Blue Mark Approved"
        intro = "Your social handles and stream thresholds passed verification."
    else:
        subject = f"Verification Update for {handle}"
        heading = "Monetization Verification Update"
        intro = "Your monetization verification attempt could not be approved."

    text_body = (
        f"Hello {handle},\n\n"
        f"{intro}\n"
        f"Details: {reason}\n"
        f"Attempts Used: {profile.Donemmynaija_failed_attempts} / {profile.MAX_VERIFICATION_ATTEMPTS}\n\n"
        f"— {_site_brand_name()}"
    )

    highlights = [
        ("Handle", handle),
        ("Status", profile.get_Donemmynaija_monetization_status_display()),
        ("Attempts Used", f"{profile.Donemmynaija_failed_attempts} / {profile.MAX_VERIFICATION_ATTEMPTS}"),
        ("Details", reason),
    ]
    if profile.Donemmynaija_blocked_until:
        highlights.append(("Cooldown Until", f"{profile.Donemmynaija_blocked_until:%Y-%m-%d %H:%M}"))

    return _send_dual_email(
        recipient=recipient,
        subject=subject,
        text_body=text_body,
        heading=heading,
        paragraphs=[intro],
        highlights=highlights,
    )