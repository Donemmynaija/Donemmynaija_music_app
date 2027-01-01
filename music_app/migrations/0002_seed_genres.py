from django.db import migrations
from django.utils.text import slugify


WORLD_GENRES = [
    "Afrobeats", "Afro-Fusion", "Afro-Pop", "Amapiano", "Alté", "Fuji", "Juju", "Highlife",
    "Hip-Hop / Rap", "Trap", "Drill", "Boom Bap", "Grime", "R&B", "Neo-Soul", "Soul",
    "Funk", "Disco", "Pop", "Synth-Pop", "K-Pop", "J-Pop", "Indie Pop", "Rock",
    "Alternative Rock", "Hard Rock", "Indie Rock", "Punk", "Metal", "Grunge", "Blues",
    "Jazz", "Smooth Jazz", "Reggae", "Dancehall", "Dub", "Ska", "Gospel", "Worship",
    "Country", "Bluegrass", "Folk", "Acoustic", "Latin", "Reggaeton", "Salsa", "Bachata",
    "Bossa Nova", "Samba", "Cumbia", "Electronic", "EDM", "House", "Deep House", "Tech House",
    "Techno", "Trance", "Dubstep", "Drum & Bass", "Garage", "Ambient", "Lo-Fi", "Chillout",
    "Classical", "Opera", "Soundtrack", "Score", "Experimental", "Spoken Word", "Podcast",
    "Comedy", "News & Talk", "Sports Talk", "Documentary",
]


def seed_genres(apps, schema_editor):
    Genre = apps.get_model("music_app", "Donemmynaija_Genre")
    for name in WORLD_GENRES:
        slug = slugify(name) or name.lower().replace(" ", "-")
        Genre.objects.get_or_create(
            Donemmynaija_slug=slug,
            defaults={"Donemmynaija_name": name},
        )


def unseed_genres(apps, schema_editor):
    Genre = apps.get_model("music_app", "Donemmynaija_Genre")
    Genre.objects.filter(Donemmynaija_name__in=WORLD_GENRES).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("music_app", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_genres, unseed_genres),
    ]