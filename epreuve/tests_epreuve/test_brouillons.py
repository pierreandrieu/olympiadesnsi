from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, UserEpreuve
from epreuve.tests_epreuve.test_soumissions import creer_situation_soumission


@override_settings(RATELIMIT_ENABLE=False)
class BrouillonsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.epreuve, cls.equipe, cls.rendu = creer_situation_soumission()
        Exercice.objects.filter(pk=cls.rendu.exercice_id).update(code_a_soumettre="python")

    def setUp(self):
        self.client.force_login(self.equipe)
        self.url = reverse("sauvegarder_brouillon", args=[self.epreuve.hashid])

    def sauvegarder(self, texte, revision=0, **champs):
        return self.client.post(self.url, {
            "exercice_id": self.rendu.exercice_id, "code": texte, "revision": revision, **champs,
        }, content_type="application/json")

    def test_brouillon_independant_de_la_soumission_et_restaure(self):
        self.assertEqual(self.sauvegarder("print(42)").json(), {"success": True, "revision": 1})
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.code_brouillon, "print(42)")
        self.assertIsNone(self.rendu.code_participant)
        self.assertEqual(self.rendu.nb_soumissions, 0)
        self.assertIsNone(self.rendu.solution_instance_participant)
        page = self.client.get(reverse("afficher_epreuve", args=[self.epreuve.hashid]))
        self.assertEqual(page.context["exercices_donnees"][0]["code_brouillon"], "print(42)")
        for ressource in ("fontawesome/css/all.min.css", "highlight/default.min.css",
                          "highlight/highlight.min.js", "codemirror/codemirror.js",
                          "mathjax/es5/tex-mml-chtml.js", "main.compat.js"):
            self.assertContains(page, ressource)
        self.assertNotContains(page, "dataTables.min.js")
        self.assertIn("no-store", page["Cache-Control"])

    def test_pas_decrasement_par_une_revision_ancienne(self):
        self.sauvegarder("version 1")
        self.assertEqual(self.sauvegarder("version 2", 1).status_code, 200)
        self.assertEqual(self.sauvegarder("ancien onglet", 1).status_code, 409)
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.code_brouillon, "version 2")

    def test_soumission_officielle_efface_version_connue(self):
        self.sauvegarder("print(42)")
        reponse = self.client.post(reverse("soumettre", args=[self.epreuve.hashid]), {
            "exercice_id": self.rendu.exercice_id, "code_soumis": "print(42)",
            "solution_instance": "42", "revision_brouillon": 1,
        }, content_type="application/json")
        self.assertTrue(reponse.json()["success"])
        self.rendu.refresh_from_db()
        self.assertIsNone(self.rendu.code_brouillon)
        self.assertEqual(self.rendu.code_participant, "print(42)")
        self.assertEqual(self.rendu.nb_soumissions, 1)

    def test_hors_delai_et_exercice_inconnu(self):
        self.assertEqual(self.sauvegarder("code", exercice_id=99999999).status_code, 404)
        Epreuve.objects.filter(pk=self.epreuve.pk).update(temps_limite=True, duree=30)
        UserEpreuve.objects.create(epreuve=self.epreuve, participant=self.equipe,
                                  debut_epreuve=timezone.now() - timedelta(minutes=31))
        self.assertEqual(self.sauvegarder("code").status_code, 409)
        self.rendu.refresh_from_db()
        self.assertIsNone(self.rendu.code_brouillon)

    def test_mode_simple_meme_soumission(self):
        self.sauvegarder("print(42)")
        afficher = reverse("afficher_epreuve", args=[self.epreuve.hashid])
        page = self.client.get(afficher + "?mode=simple")
        self.assertTemplateUsed(page, "epreuve/afficher_simple.html")
        self.assertContains(page, 'aria-label="Navigation principale"')
        self.assertContains(page, f'href="{reverse("espace_participant")}"')
        self.assertContains(page, "print(42)")
        reponse = self.client.post(reverse("soumettre", args=[self.epreuve.hashid]), {
            "mode": "simple", "exercice_id": self.rendu.exercice_id, "code_soumis": "print(42)",
            "solution_instance": "42", "revision_brouillon": "1",
        })
        self.assertEqual(reponse.status_code, 302)
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.nb_soumissions, 1)
