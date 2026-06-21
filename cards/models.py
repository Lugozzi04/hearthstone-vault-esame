from django.db import models


class CardClass(models.TextChoices):
    NEUTRAL = "NEUTRAL", "Neutrale"
    DEMONHUNTER = "DEMONHUNTER", "Demon Hunter"
    DRUID = "DRUID", "Druido"
    HUNTER = "HUNTER", "Cacciatore"
    MAGE = "MAGE", "Mago"
    PALADIN = "PALADIN", "Paladino"
    PRIEST = "PRIEST", "Sacerdote"
    ROGUE = "ROGUE", "Ladro"
    SHAMAN = "SHAMAN", "Sciamano"
    WARLOCK = "WARLOCK", "Stregone"
    WARRIOR = "WARRIOR", "Guerriero"
    DEATHKNIGHT = "DEATHKNIGHT", "Death Knight"


class CardType(models.TextChoices):
    MINION = "MINION", "Minion"
    SPELL = "SPELL", "Spell"
    WEAPON = "WEAPON", "Weapon"
    HERO = "HERO", "Hero"
    HERO_POWER = "HERO_POWER", "Hero Power"
    LOCATION = "LOCATION", "Location"
    ENCHANTMENT = "ENCHANTMENT", "Enchantment"
    GAME_MODE = "GAME_MODE", "Game Mode"
    UNKNOWN = "UNKNOWN", "Sconosciuto"


class Card(models.Model):
    card_id = models.CharField(max_length=32, unique=True, db_index=True)
    dbf_id = models.PositiveIntegerField(blank=True, null=True, unique=True)
    name = models.CharField(max_length=200, db_index=True)
    text = models.TextField(blank=True)
    flavor = models.TextField(blank=True)
    artist = models.CharField(max_length=120, blank=True)
    card_class = models.CharField(
        max_length=16,
        choices=CardClass.choices,
        default=CardClass.NEUTRAL,
        db_index=True,
    )
    card_type = models.CharField(
        max_length=20,
        choices=CardType.choices,
        default=CardType.UNKNOWN,
        db_index=True,
    )
    rarity = models.CharField(max_length=24, blank=True, db_index=True)
    set_name = models.CharField(max_length=64, blank=True, db_index=True)
    cost = models.PositiveSmallIntegerField(blank=True, null=True, db_index=True)
    attack = models.PositiveSmallIntegerField(blank=True, null=True)
    health = models.PositiveSmallIntegerField(blank=True, null=True)
    durability = models.PositiveSmallIntegerField(blank=True, null=True)
    armor = models.PositiveSmallIntegerField(blank=True, null=True)
    collectible = models.BooleanField(default=False, db_index=True)
    elite = models.BooleanField(default=False)
    race = models.CharField(max_length=64, blank=True, db_index=True)
    faction = models.CharField(max_length=64, blank=True)
    mechanics = models.JSONField(default=list, blank=True)
    multi_class_group = models.CharField(max_length=64, blank=True)
    classes = models.JSONField(default=list, blank=True)
    classes_text = models.CharField(max_length=128, blank=True, default="", db_index=True)
    raw_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'mazzi_card'
        ordering = ["card_class", "cost", "name"]

    def __str__(self):
        mana = "?" if self.cost is None else self.cost
        return f"{self.name} ({self.class_label}, {mana})"

    @property
    def art_url(self):
        return f"https://art.hearthstonejson.com/v1/render/latest/enUS/256x/{self.card_id}.png"

    @property
    def class_label(self):
        from cards.services import display_card_class

        return display_card_class(self)

    @property
    def set_code(self):
        from cards.services import normalize_set_code

        return normalize_set_code(self)

    @property
    def set_label(self):
        from cards.services import display_set_label

        return display_set_label(self)

    @property
    def is_standard_legal(self):
        from cards.services import is_standard_card

        return is_standard_card(self)

    @property
    def is_wild_legal(self):
        from cards.services import is_wild_card

        return is_wild_card(self)
