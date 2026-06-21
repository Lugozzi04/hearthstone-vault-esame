from pathlib import Path

from django.core.management.base import BaseCommand
from django.core.management import call_command

FIXTURE_DIR = Path("fixtures")


class Command(BaseCommand):
    help = "Popola il database con i dati seed preconfezionati."

    def handle(self, *args, **options):
        from cards.models import Card
        from home.permissions import ensure_default_groups

        seed_path = FIXTURE_DIR / "seed_data.json"
        if not seed_path.exists():
            self.stdout.write(self.style.ERROR(f"{seed_path} non trovato."))
            return

        if not Card.objects.exists():
            self.stdout.write("Importo le carte da HearthstoneJSON...")
            call_command("import_hearthstonejson")

        call_command("loaddata", str(seed_path))

        ensure_default_groups()

        self.stdout.write(self.style.SUCCESS("Database popolato."))
