from django.core.cache import cache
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
        self.assertContains(reponse, f'href="{reverse("olympiades_demande_lien")}"')

    def test_about_page_status_code(self):
        response = self.client.get(reverse("about"))
        self.assertEqual(response.status_code, 200)
