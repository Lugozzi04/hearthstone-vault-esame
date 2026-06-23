from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from cards.models import Card, CardClass
from decks.models import Deck, DeckFormat

User = get_user_model()


class TestDeckGalleryView(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="testuser", password="testpass123")
        cls.card = Card.objects.create(
            card_id="TEST_001", dbf_id=99999, name="Carta Test",
            card_class=CardClass.MAGE, card_type="MINION", cost=3,
            rarity="COMMON", collectible=True,
        )
        cls.deck_mage = Deck.objects.create(
            title="Mazzo Mage Test", owner=cls.user,
            hero_class=CardClass.MAGE, format=DeckFormat.STANDARD,
            description="Un mazzo mage di test",
        )
        cls.deck_rogue = Deck.objects.create(
            title="Mazzo Rogue Test", owner=cls.user,
            hero_class=CardClass.ROGUE, format=DeckFormat.STANDARD,
            description="Un mazzo rogue di test",
        )
        cls.url = reverse("decks:deck_gallery")

    def setUp(self):
        self.client = Client()

    def test_url_esiste(self):
        self.assertTrue(self.url is not None)

    def test_template_corretto(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "decks/deck_gallery.html")

    def test_anonimo_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_registrato_200(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_senza_filtri_mostra_tutti(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Mazzo Mage Test")
        self.assertContains(response, "Mazzo Rogue Test")

    def test_filtro_classe(self):
        response = self.client.get(self.url, {"class": CardClass.MAGE})
        self.assertContains(response, "Mazzo Mage Test")
        self.assertNotContains(response, "Mazzo Rogue Test")

    def test_ricerca_titolo(self):
        response = self.client.get(self.url, {"q": "Mage"})
        self.assertContains(response, "Mazzo Mage Test")
        self.assertNotContains(response, "Mazzo Rogue Test")

    def test_ricerca_senza_match(self):
        response = self.client.get(self.url, {"q": "xyznonesiste"})
        self.assertEqual(response.status_code, 200)

    def test_filtro_classe_inesistente(self):
        response = self.client.get(self.url, {"class": "GUERRIERO"})
        self.assertEqual(response.status_code, 200)

    def test_context_no_neutral(self):
        response = self.client.get(self.url)
        classes = [c[0] for c in response.context["available_classes"]]
        self.assertNotIn(CardClass.NEUTRAL, classes)

    def tearDown(self):
        del self.client
