from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from tournaments.forms import validate_battle_tag


class TestValidateBattleTag(SimpleTestCase):

    def setUp(self):
        self.valido = "Jakub#1249"

    def test_funzione_esiste(self):
        self.assertTrue(callable(validate_battle_tag))

    def test_valido_formato_standard(self):
        result = validate_battle_tag(self.valido)
        self.assertEqual(result, self.valido)

    def test_valido_con_spazi(self):
        result = validate_battle_tag("  Lugozzi#1234  ")
        self.assertEqual(result, "Lugozzi#1234")

    def test_valido_minimo(self):
        result = validate_battle_tag("a#bb")
        self.assertEqual(result, "a#bb")

    def test_valido_unicode(self):
        result = validate_battle_tag("Pingüino#1234")
        self.assertEqual(result, "Pingüino#1234")

    def test_invalido_senza_cancelletto(self):
        self.assertRaises(ValidationError, validate_battle_tag, "NomeSenza")

    def test_invalido_solo_cancelletto(self):
        self.assertRaises(ValidationError, validate_battle_tag, "#")

    def test_invalido_troppo_corto(self):
        self.assertRaises(ValidationError, validate_battle_tag, "#12")

    def test_invalido_None(self):
        self.assertRaises(ValidationError, validate_battle_tag, None)

    def test_invalido_vuota(self):
        self.assertRaises(ValidationError, validate_battle_tag, "")

    def test_invalido_solo_spazi(self):
        self.assertRaises(ValidationError, validate_battle_tag, "   ")

    def tearDown(self):
        del self.valido
