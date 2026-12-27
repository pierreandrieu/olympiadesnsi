from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import Group, User
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from olympiadesnsi.cache_statique import CacheStatiqueVersionne


@override_settings(
    DEBUG=False,
    STATIC_URL="/static/",
    STATIC_VERSION="version-test",
    WHITENOISE_AUTOREFRESH=False,
    WHITENOISE_USE_FINDERS=False,
    WHITENOISE_MAX_AGE=60,
    MIDDLEWARE=[
        "olympiadesnsi.cache_statique.CacheStatiqueVersionne",
        "whitenoise.middleware.WhiteNoiseMiddleware",
    ],
)
class CacheStatiqueTests(SimpleTestCase):
    def setUp(self):
        dossier = self.enterContext(TemporaryDirectory())
        racine = Path(dossier)
        for chemin in ("css/exemple.css", "vendor/exemple.css"):
            fichier = racine / chemin
            fichier.parent.mkdir(parents=True, exist_ok=True)
            fichier.write_text("body { color: black; }")
        self.enterContext(override_settings(STATIC_ROOT=dossier))

    def verifier_ressource(self, url, statut=200, **entetes):
        reponse = self.client.get(url, **entetes)
        self.addCleanup(reponse.close)
        self.assertEqual(reponse.status_code, statut)
        return reponse

    def test_version_courante_et_validateur(self):
        url = "/static/css/exemple.css?v=version-test"
        reponse = self.verifier_ressource(url)
        self.assertIn("max-age=604800", reponse["Cache-Control"])
        self.assertNotIn("immutable", reponse["Cache-Control"])
        conditionnelle = self.verifier_ressource(url, 304, HTTP_IF_NONE_MATCH=reponse["ETag"])
        self.assertIn("max-age=604800", conditionnelle["Cache-Control"])

    def test_absence_ancienne_version_et_version_dupliquee(self):
        for suffixe in ("", "?v=ancienne", "?v=version-test&v=version-test"):
            with self.subTest(suffixe=suffixe):
                reponse = self.verifier_ressource("/static/css/exemple.css" + suffixe)
                self.assertIn("max-age=60", reponse["Cache-Control"])
                self.assertNotIn("max-age=604800", reponse["Cache-Control"])

    def test_bibliotheque_sans_version(self):
        reponse = self.verifier_ressource("/static/vendor/exemple.css")
        self.assertIn("max-age=3600", reponse["Cache-Control"])

    def test_bibliotheque_versionnee(self):
        reponse = self.verifier_ressource("/static/vendor/exemple.css?v=version-test")
        self.assertIn("max-age=604800", reponse["Cache-Control"])

    @override_settings(DEBUG=True)
    def test_debug_sans_cache_long(self):
        reponse = self.verifier_ressource("/static/vendor/exemple.css?v=version-test")
        self.assertNotIn("max-age=604800", reponse["Cache-Control"])
        self.assertNotIn("max-age=3600", reponse["Cache-Control"])

    def test_pas_de_cache_long_sur_page_ou_reponse_privee(self):
        for url, controle, statut in (
            ("/inscription/olympiades/connexion/?v=version-test", "public, max-age=60", 200),
            ("/static/css/exemple.css?v=version-test", "private, no-store", 200),
            ("/static/css/exemple.css?v=version-test", "public, no-cache", 200),
            ("/static/css/exemple.css?v=version-test", "public, max-age=60", 404),
        ):
            with self.subTest(url=url, controle=controle, statut=statut):
                reponse = HttpResponse(status=statut, headers={
                    "Cache-Control": controle, "ETag": '"exemple"',
                })
                middleware = CacheStatiqueVersionne(lambda request: reponse)
                resultat = middleware(RequestFactory().get(url))
                self.assertEqual(resultat["Cache-Control"], controle)


@override_settings(RATELIMIT_ENABLE=False, STATIC_VERSION="version-test")
class DependancesPagesTests(TestCase):
    def test_pages_simples_sans_scripts_superflus(self):
        for nom in ("home", "olympiades_connexion_enseignant", "donnees_personnelles"):
            with self.subTest(nom=nom):
                page = self.client.get(reverse(nom))
                self.assertContains(page, "bootstrap.min.css?v=version-test")
                for fichier in ("jquery.min.js", "dataTables.min.js", "default.min.css",
                                "all.min.css", "bootstrap.bundle.min.js"):
                    self.assertNotContains(page, fichier)

    def test_icones_sur_a_propos(self):
        page = self.client.get(reverse("about"))
        self.assertContains(page, "fontawesome/css/all.min.css?v=version-test")
        self.assertNotContains(page, "jquery.min.js")

    def test_groupes_avec_datatables_et_jquery(self):
        utilisateur = User.objects.create_user(username="organisateur-ressources")
        utilisateur.groups.add(Group.objects.get_or_create(name="Organisateur")[0])
        self.client.force_login(utilisateur)
        page = self.client.get(reverse("groupes_organisateur"))
        self.assertContains(page, "jquery.min.js?v=version-test")
        self.assertContains(page, "dataTables.min.js?v=version-test")
        self.assertContains(page, "dataTables.dataTables.min.css?v=version-test")
        self.assertContains(page, "espace_orga.js?v=version-test")
        html = page.content.decode()
        self.assertLess(html.index("jquery.min.js"), html.index("dataTables.min.js"))
        self.assertLess(html.index("dataTables.min.js"), html.index("espace_orga.js"))
