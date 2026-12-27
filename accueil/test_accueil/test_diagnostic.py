from django.test import TestCase, override_settings
from django.urls import reverse
from django.test import Client


class DiagnosticTests(TestCase):
    def test_diagnostic_public(self):
        reponse = self.client.get(reverse("diagnostic_client"))
        self.assertContains(reponse, "Vérifier le poste informatique")
        self.assertContains(reponse, "diagnostic_client.js")
        self.assertNotContains(reponse, "cdnjs.cloudflare.com")
        self.assertContains(reponse, "Ce que cela signifie")
        self.assertNotContains(reponse, 'id="rapport"')
        self.assertNotContains(reponse, 'id="wasm"')
        self.assertContains(reponse, 'aria-label="Navigation principale"')

    @override_settings(DEBUG=False)
    def test_404_personnalisee(self):
        reponse = self.client.get("/page-inexistante-test/")
        self.assertContains(reponse, "Page introuvable", status_code=404)
        self.assertNotContains(reponse, "URLconf", status_code=404)
        self.assertContains(reponse, 'aria-label="Navigation principale"', status_code=404)

    def test_lien_enseignant_inconnu(self):
        reponse = self.client.get(reverse("olympiades_portail", args=["lien-inconnu"]))
        self.assertContains(reponse, "Demander un nouveau lien", status_code=404)

    def test_csrf_personnalisee(self):
        reponse = Client(enforce_csrf_checks=True).post(reverse("olympiades_deconnexion_enseignant"))
        self.assertContains(reponse, "<h1>La demande n&#x27;a pas pu être validée</h1>", status_code=403, html=True)
