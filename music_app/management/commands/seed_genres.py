from django.core.management.base import BaseCommand
from django.utils.text import slugify
from music_app.models import Donemmynaija_Genre

DEFAULT_GENRES = [
    "Afrobeats",
    "Amapiano",
    "Afro-Fusion",
    "Hip-Hop / Rap",
    "R&B",
    "Trap",
    "Dancehall",
    "Reggae",
    "Gospel",
    "Highlife",
    "Pop",
    "Alté",
]


class Command(BaseCommand):
    help = "Seed default Donemmynaija Music genres"

    def handle(self, *args, **options):
        created_count = 0
        for name in DEFAULT_GENRES:
            _, created = Donemmynaija_Genre.objects.get_or_create(
                Donemmynaija_slug=slugify(name),
                defaults={"Donemmynaija_name": name},
            )
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {created_count} new genres."))