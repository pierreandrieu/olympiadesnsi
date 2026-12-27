from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils import timezone
from epreuve.models import Epreuve, Exercice, JeuDeTest
from django.test import TestCase
from django.urls import reverse


class AccueilViewTest(TestCase):
    def setUp(self):
        cache.clear()

    def test_home_status_code(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_home_donne_acces_aux_inscriptions(self):
        reponse = self.client.get(reverse("home"))
        self.assertContains(reponse, f'href="{reverse("olympiades_connexion_enseignant")}"')

    def test_about_page_status_code(self):
        response = self.client.get(reverse("about"))
        self.assertEqual(response.status_code, 200)


    def test_accueil_lien_annale(self):
        reponse = self.client.get(reverse("home"))
        self.assertContains(reponse, f'href="{reverse("annale_2025")}"')

    @patch.dict("os.environ", {"OLYMPIADES_ANNALE_JEUX_PUBLICS": "0", "OLYMPIADES_CONSOLE_ANNALE_URL": "https://exemple.invalid/"})
    def test_annale_publique_sans_resultat_ni_inscription(self):
        referent = User.objects.create_user(username="jury_annales")
        maintenant = timezone.now()
        epreuve = Epreuve.objects.create(nom="Olympiades NSI 2025", referent=referent,
                                         date_debut=maintenant-timedelta(days=2),
                                         date_fin=maintenant-timedelta(days=1), duree=100)
        exercice = Exercice.objects.create(epreuve=epreuve, titre="Exercice public",
                                            enonce="Un énoncé public", avec_jeu_de_test=True)
        JeuDeTest.objects.create(exercice=exercice, instance="instance privee", reponse="resultat secret")
        reponse = self.client.get(reverse("annale_2025"))
        self.assertContains(reponse, "Un énoncé public")
        self.assertNotContains(reponse, "resultat secret")
        self.assertNotContains(reponse, "instance privee")
        self.assertNotContains(reponse, "data-console-annale")
        self.assertFalse(epreuve.participant_entries.exists())

    def test_annale_absente(self):
        self.assertEqual(self.client.get(reverse("annale_2025")).status_code, 404)

    def test_annale_non_close(self):
        referent = User.objects.create_user(username="jury_annales")
        maintenant = timezone.now()
        Epreuve.objects.create(nom="Olympiades NSI 2025", referent=referent,
                               date_debut=maintenant, date_fin=maintenant+timedelta(days=1), duree=100)
        self.assertEqual(self.client.get(reverse("annale_2025")).status_code, 404)
