import os
from io import BytesIO

from django.core.exceptions import ValidationError
from PIL import Image, ImageOps

REQUIRED_COVER_SIZE = (3000, 3000)


def validate_wav_audio(audio_file):
    if not audio_file:
        raise ValidationError("Audio file is required and must be in WAV format (.wav).")

    filename = (getattr(audio_file, "name", "") or "").lower()
    ext = os.path.splitext(filename)[1]
    if ext != ".wav":
        raise ValidationError("Only WAV audio files (.wav) are accepted.")

    content_type = (getattr(audio_file, "content_type", "") or "").lower()
    if content_type and content_type not in {
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/vnd.wave",
        "application/octet-stream",
    }:
        raise ValidationError("Invalid audio format. Please upload a valid WAV file (.wav).")

    pos = audio_file.tell() if hasattr(audio_file, "tell") else None
    try:
        header = audio_file.read(12)
        if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            raise ValidationError("Corrupted or non-WAV audio file. Upload a valid RIFF/WAVE .wav file.")
    finally:
        if pos is not None and hasattr(audio_file, "seek"):
            audio_file.seek(pos)


def validate_3000_cover_image(image_file):
    if not image_file:
        raise ValidationError("Cover artwork is required and must be exactly 3000px by 3000px.")

    pos = image_file.tell() if hasattr(image_file, "tell") else None
    try:
        raw = image_file.read()
        if not raw:
            raise ValidationError("Cover artwork file is empty.")
        with Image.open(BytesIO(raw)) as img:
            normalized = ImageOps.exif_transpose(img)
            width, height = normalized.size
            if (width, height) != REQUIRED_COVER_SIZE:
                raise ValidationError(
                    f"Cover artwork must be exactly 3000px by 3000px (yours is {width}px by {height}px)."
                )
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Invalid image file. Upload a valid 3000px by 3000px cover artwork.") from exc
    finally:
        if pos is not None and hasattr(image_file, "seek"):
            image_file.seek(pos)