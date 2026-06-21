import json
from pathlib import Path
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand
from django.db import transaction

from cards.models import Card, CardClass, CardType
from decks.models import Deck, DeckCard
from meta.models import MetaTierEntry


DEFAULT_URL = "https://api.hearthstonejson.com/v1/latest/enUS/cards.json"


def normalize_choice(value, valid_choices, fallback):
    if value in valid_choices:
        return value
    return fallback


class Command(BaseCommand):
    help = "Download HearthstoneJSON and populate the local SQLite database."

    def add_arguments(self, parser):
        parser.add_argument("--url", default=DEFAULT_URL)
        parser.add_argument(
            "--cache",
            default=str(Path("data") / "hearthstonejson" / "cards.json"),
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing Hearthstone tables before importing.",
        )
    def handle(self, *args, **options):
        url = options["url"]
        cache_path = Path(options["cache"])
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        self.stdout.write(self.style.NOTICE(f"Downloading {url}"))
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request) as response:
            payload = response.read().decode("utf-8")

        cache_path.write_text(payload, encoding="utf-8")
        cards_data = json.loads(payload)
        self.stdout.write(self.style.NOTICE(f"Cached source at {cache_path}"))

        if options["clear"]:
            self.stdout.write(self.style.WARNING("Clearing existing Hearthstone data"))
            DeckCard.objects.all().delete()
            MetaTierEntry.objects.all().delete()
            Deck.objects.all().delete()
            Card.objects.all().delete()

        card_class_values = {choice[0] for choice in CardClass.choices}
        card_type_values = {choice[0] for choice in CardType.choices}

        cards = []
        for item in cards_data:
            mechanics = []
            for mechanic in item.get("mechanics", []) or []:
                if isinstance(mechanic, dict):
                    mechanics.append(mechanic.get("name", mechanic))
                else:
                    mechanics.append(mechanic)

            cards.append(
                Card(
                    card_id=item["id"],
                    dbf_id=item.get("dbfId"),
                    name=item.get("name", ""),
                    text=item.get("text", ""),
                    flavor=item.get("flavor", ""),
                    artist=item.get("artist", ""),
                    card_class=normalize_choice(
                        item.get("cardClass", CardClass.NEUTRAL),
                        card_class_values,
                        CardClass.NEUTRAL,
                    ),
                    card_type=normalize_choice(
                        item.get("type", CardType.UNKNOWN),
                        card_type_values,
                        CardType.UNKNOWN,
                    ),
                    rarity=item.get("rarity", ""),
                    set_name=item.get("set", ""),
                    cost=item.get("cost"),
                    attack=item.get("attack"),
                    health=item.get("health"),
                    durability=item.get("durability"),
                    armor=item.get("armor"),
                    collectible=bool(item.get("collectible", False)),
                    elite=item.get("elite", False),
                    race=item.get("race", ""),
                    faction=item.get("faction", ""),
                    mechanics=mechanics,
                    multi_class_group=item.get("multiClassGroup", ""),
                    classes=item.get("classes", []) or [],
                    classes_text=("," + ",".join(item.get("classes", []) or []) + ",")
                    if item.get("classes", [])
                    else "",
                    raw_data=item,
                )
            )

        with transaction.atomic():
            Card.objects.bulk_create(
                cards,
                batch_size=1000,
                update_conflicts=True,
                update_fields=[
                    "dbf_id",
                    "name",
                    "text",
                    "flavor",
                    "artist",
                    "card_class",
                    "card_type",
                    "rarity",
                    "set_name",
                    "cost",
                    "attack",
                    "health",
                    "durability",
                    "armor",
                    "collectible",
                    "elite",
                    "race",
                    "faction",
                    "mechanics",
                    "multi_class_group",
                    "classes",
                    "classes_text",
                    "raw_data",
                ],
                unique_fields=["card_id"],
            )
        self.stdout.write(self.style.SUCCESS(f"Imported {len(cards)} cards"))

        self.stdout.write(self.style.SUCCESS("Import finished"))
