from datetime import timedelta
from xml.etree import ElementTree

from django.contrib.auth.models import User
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve
from olympiadesnsi.referencement import IndexationPublique, PAGES_PUBLIQUES


ORIGINE = "https://ac-versailles.olympiades-nsi.fr"
HOTE = "ac-versailles.olympiades-nsi.fr"


@override_settings(
    DEBUG=False,
    ALLOWED_HOSTS=[HOTE, "testserver"],
    OLYMPIADES_URL_PUBLIQUE=ORIGINE,
    SECURE_SSL_REDIRECT=False,
    RATELIMIT_ENABLE=False,
)
class ReferencementTests(TestCase):
    def obtenir(self, chemin):
        return self.client.get(chemin, secure=True, HTTP_HOST=HOTE)

    def creer_annale(self, nom_referent, close=True):
        referent = User.objects.create_user(username=nom_referent)
        maintenant = timezone.now()
        return Epreuve.objects.create(
            nom="Olympiades NSI 2025", referent=referent,
            date_debut=maintenant - timedelta(days=2),
            date_fin=maintenant + timedelta(days=-1 if close else 1),
        )

    def urls_sitemap(self):
        reponse = self.obtenir(reverse("sitemap_xml"))
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("application/xml", reponse["Content-Type"])
        xml = ElementTree.fromstring(reponse.content)
        return {loc.text for loc in xml.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}

    def test_metadonnees_pages_publiques(self):
        self.creer_annale("jury")
        for nom, (titre, description) in PAGES_PUBLIQUES.items():
            with self.subTest(nom=nom):
                chemin = reverse(nom)
                reponse = self.obtenir(chemin)
                self.assertContains(reponse, f"<title>{titre}</title>", html=True)
                self.assertContains(reponse, 'name="description"')
                self.assertContains(reponse, f'<link rel="canonical" href="{ORIGINE}{chemin}">', html=True)
                self.assertContains(reponse, 'property="og:title"')
                self.assertNotIn("X-Robots-Tag", reponse)

    def test_requete_avec_parametres_canonique_sans_parametres(self):
        reponse = self.obtenir(reverse("home") + "?source=lettre")
        self.assertContains(reponse, f'<link rel="canonical" href="{ORIGINE}/">', html=True)
        self.assertNotContains(reponse, "source=lettre")

    def test_pages_privees_et_erreurs_non_indexables(self):
        for chemin in (
            reverse("olympiades_connexion_enseignant"),
            reverse("espace_organisateur"),
            reverse("olympiades_portail", args=["lien-inconnu"]),
            reverse("olympiades_guide_portail", args=["lien-inconnu"]),
            "/admin/",
            "/page-inexistante/",
            reverse("annale_2025"),
        ):
            with self.subTest(chemin=chemin):
                reponse = self.obtenir(chemin)
                self.assertEqual(reponse["X-Robots-Tag"], "noindex, nofollow")
                if reponse.status_code == 200:
                    self.assertNotContains(reponse, 'rel="canonical"')

    def test_sitemap_liste_exacte(self):
        self.creer_annale("jury")
        self.assertEqual(
            self.urls_sitemap(),
            {ORIGINE + reverse(nom) for nom in PAGES_PUBLIQUES},
        )

    def test_annale_absente_ou_non_close(self):
        cible = ORIGINE + reverse("annale_2025")
        self.assertNotIn(cible, self.urls_sitemap())
        self.creer_annale("jury", close=False)
        self.assertNotIn(cible, self.urls_sitemap())

    def test_annale_ambigue(self):
        self.creer_annale("jury1")
        self.creer_annale("jury2")
        self.assertNotIn(ORIGINE + reverse("annale_2025"), self.urls_sitemap())
        self.assertEqual(self.obtenir(reverse("annale_2025")).status_code, 404)

    def test_robots_txt(self):
        reponse = self.obtenir(reverse("robots_txt"))
        self.assertContains(reponse, f"Sitemap: {ORIGINE}/sitemap.xml")
        self.assertContains(reponse, "User-agent: *")
        self.assertNotContains(reponse, "Disallow: /")
        self.assertIn("text/plain", reponse["Content-Type"])

    def test_autre_hote_et_http_non_indexables(self):
        for options in ({"secure": True}, {"secure": False, "HTTP_HOST": HOTE}):
            with self.subTest(options=options):
                reponse = self.client.get(reverse("home"), **options)
                self.assertEqual(reponse["X-Robots-Tag"], "noindex, nofollow")

    @override_settings(DEBUG=True)
    def test_debug_non_indexable(self):
        self.assertEqual(self.obtenir(reverse("home"))["X-Robots-Tag"], "noindex, nofollow")

    def test_ressources_statiques_et_html_distincts(self):
        requete = RequestFactory().get("/static/images/favicon.ico")
        fichier = HttpResponse(b"image", content_type="image/x-icon")
        with self.assertNumQueries(0):
            reponse = IndexationPublique(lambda r: fichier)(requete)
        self.assertNotIn("X-Robots-Tag", reponse)

        requete = RequestFactory().get("/static/console_annale/index.html")
        fichier = HttpResponse("<html></html>", content_type="text/html")
        reponse = IndexationPublique(lambda r: fichier)(requete)
        self.assertEqual(reponse["X-Robots-Tag"], "noindex, nofollow")
