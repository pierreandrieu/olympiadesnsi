from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, JeuDeTest
from epreuve.services.enonces import nettoyer_enonce
from epreuve.templatetags.enonces import html_enonce


class NettoyageEnonceTest(SimpleTestCase):
    def test_conserve_mise_en_forme_et_formules(self):
        html = nettoyer_enonce('<h4>Objectif</h4><p><strong>Somme</strong> $x^2$</p>'
                               '<table><tr><td>9</td></tr></table>'
                               '<div class="enonce-consigne">Consigne</div><code>&lt;div&gt;</code>')
        for fragment in ('<h4>Objectif</h4>', '<strong>Somme</strong>', '$x^2$',
                         '<td>9</td>', 'class="enonce-consigne"', '&lt;div&gt;'):
            self.assertIn(fragment, html)

    def test_retire_html_actif_et_styles_dangereux(self):
        html = nettoyer_enonce('<script>alert(1)</script><img src=x onerror=alert(1)>'
                               '<p onclick="alert(1)" style="color:red;position:fixed">'
                               '<a href="javascript:alert(1)">Lien</a></p>')
        for fragment in ('script', 'onerror', 'onclick', 'position', 'javascript:', '<img'):
            self.assertNotIn(fragment, html)
        self.assertIn('Lien', html)

    def test_filtre_django(self):
        self.assertEqual(html_enonce('<b>Texte</b>'), '<b>Texte</b>')


class AnnaleEnonceTest(TestCase):
    def setUp(self):
        cache.clear()
        instant = timezone.now()
        jury = User.objects.create_user(username="jury_enonces")
        self.epreuve = Epreuve.objects.create(
            nom="Olympiades NSI 2025", code="annale-tests-enonces", referent=jury,
            date_debut=instant - timedelta(days=2), date_fin=instant - timedelta(days=1), duree=100,
        )

    @patch.dict("os.environ", {"OLYMPIADES_ANNALE_JEUX_PUBLICS": "0"})
    def test_rendu_public_html_sans_donnees_de_correction(self):
        exercice = Exercice.objects.create(
            epreuve=self.epreuve, titre="Somme", avec_jeu_de_test=True,
            enonce='<p><strong>Consigne</strong></p><script>alert("XSS")</script>',
            enonce_code='<code>texte littéral</code>',
        )
        JeuDeTest.objects.create(exercice=exercice, instance="INSTANCE_PRIVEE", reponse="REPONSE_PRIVEE")
        reponse = self.client.get(reverse("annale_2025"))
        self.assertContains(reponse, '<strong>Consigne</strong>')
        self.assertContains(reponse, '&lt;code&gt;texte littéral&lt;/code&gt;')
        self.assertNotContains(reponse, 'alert("XSS")')
        self.assertNotContains(reponse, "INSTANCE_PRIVEE")
        self.assertNotContains(reponse, "REPONSE_PRIVEE")
        self.assertFalse(self.epreuve.participant_entries.exists())


    @patch.dict("os.environ", {"OLYMPIADES_ANNALE_JEUX_PUBLICS": "1"})
    def test_un_jeu_public_litteral_sans_reponse(self):
        exercice = Exercice.objects.create(
            epreuve=self.epreuve, titre="Exercice 1 : code HTML",
            enonce="Remettez les balises dans l'ordre.", avec_jeu_de_test=True,
        )
        JeuDeTest.objects.create(exercice=exercice, instance="<script>\n</script>\n<html>",
                                 reponse="CORRIGE_SECRET")
        JeuDeTest.objects.create(exercice=exercice, instance="AUTRE_INSTANCE",
                                 reponse="AUTRE_CORRIGE")
        exercice_sans_jeu = Exercice.objects.create(
            epreuve=self.epreuve, titre="Sans jeu de test", avec_jeu_de_test=False,
        )
        JeuDeTest.objects.create(exercice=exercice_sans_jeu, instance="INSTANCE_INACTIVE", reponse="SECRET")
        reponse = self.client.get(reverse("annale_2025"))
        self.assertContains(reponse, "&lt;script&gt;\n&lt;/script&gt;\n&lt;html&gt;")
        self.assertNotContains(reponse, "<script>\n</script>\n<html>")
        self.assertNotContains(reponse, "CORRIGE_SECRET")
        self.assertNotContains(reponse, "AUTRE_INSTANCE")
        self.assertNotContains(reponse, "AUTRE_CORRIGE")
        self.assertNotContains(reponse, "INSTANCE_INACTIVE")
        self.assertFalse(self.epreuve.participant_entries.exists())
