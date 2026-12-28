"""Référencement limité aux pages éditoriales publiques des Olympiades."""

from xml.etree import ElementTree

from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_safe


# Une seule liste d'autorisation pour le sitemap, les titres et l'indexation.
# Les URL privées, même nouvelles, ne sont jamais ajoutées automatiquement.
PAGES_PUBLIQUES = {
    "home": (
        "Olympiades NSI 2027 – Concours académique de Première NSI",
        "Concours informatique pour les élèves de Première NSI des académies de Versailles, "
        "Toulouse et Montpellier. Inscriptions, présentation des épreuves et annales.",
    ),
    "annale_2025": (
        "Annales Olympiades NSI 2025 – Épreuve pratique de programmation",
        "Découvrez en accès libre les exercices de programmation et d'algorithmique "
        "de l'épreuve pratique des Olympiades de NSI 2025.",
    ),
    "nouveautes": (
        "Olympiades NSI – Nouveautés de l'édition 2027",
        "Les nouveautés de la plateforme des Olympiades de NSI pour les candidats, "
        "les enseignants et le jury.",
    ),
    "olympiades_guide": (
        "Olympiades NSI – Guide des enseignants",
        "Comment inscrire les élèves, préparer les épreuves écrite et pratique, "
        "gérer les équipes et organiser les entraînements aux annales.",
    ),
    "diagnostic_client": (
        "Olympiades NSI – Vérification des postes informatiques",
        "Vérifiez la compatibilité des navigateurs et de l'environnement Python "
        "sur les postes des élèves avant le concours.",
    ),
    "about": (
        "Olympiades NSI – Organisation du concours",
        "Présentation des comités d'organisation des Olympiades académiques de NSI "
        "de Versailles, Toulouse et Montpellier.",
    ),
    "donnees_personnelles": (
        "Olympiades NSI – Gestion des données",
        "Informations sur les données traitées dans le cadre des inscriptions "
        "et de la participation aux Olympiades de NSI.",
    ),
}


def url_publique(nom):
    # Ne pas construire les URL canoniques à partir du Host envoyé par un client.
    return settings.OLYMPIADES_URL_PUBLIQUE.rstrip("/") + reverse(nom)


def nom_page_publique(request):
    correspondance = getattr(request, "resolver_match", None)
    if correspondance is None:
        return None
    nom = correspondance.view_name
    if nom in PAGES_PUBLIQUES and request.path_info == reverse(nom):
        return nom
    return None


def sur_origine_publique(request):
    return (
        not settings.DEBUG
        and request.is_secure()
        and "https://" + request.get_host().lower() == settings.OLYMPIADES_URL_PUBLIQUE.rstrip("/").lower()
    )


def contexte_referencement(request):
    """Métadonnées des seules routes publiques explicitement autorisées."""
    nom = nom_page_publique(request)
    if nom is None:
        return {}
    titre, description = PAGES_PUBLIQUES[nom]
    return {"referencement": {
        "titre": titre,
        "description": description,
        "canonique": url_publique(nom),
    }}


class IndexationPublique:
    """Refus d'indexation par défaut, sans modifier les contrôles d'accès."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        reponse = self.get_response(request)

        # Ne pas modifier les réponses des ressources statiques ordinaires
        # (notamment les images utilisées par les moteurs de recherche).
        type_contenu = reponse.get("Content-Type", "").split(";", 1)[0].lower()
        if (
            request.path_info.startswith(settings.STATIC_URL)
            and reponse.status_code in (200, 304)
            and (type_contenu.startswith(("image/", "font/"))
                 or type_contenu in ("text/css", "text/javascript", "application/javascript"))
        ):
            return reponse

        if (
            reponse.status_code == 200
            and request.method in ("GET", "HEAD")
            and sur_origine_publique(request)
            and (nom_page_publique(request) is not None
                 or request.path_info in ("/robots.txt", "/sitemap.xml"))
        ):
            return reponse

        reponse["X-Robots-Tag"] = "noindex, nofollow"
        return reponse


def annale_2025_disponible():
    # Même règle que la vue publique annale_2025 : nom exact, sujet unique et clos.
    # Aucun énoncé, aucun jeu de test ni aucune donnée de participation n'est lu.
    from epreuve.models import Epreuve

    fins = list(
        Epreuve.objects.filter(nom="Olympiades NSI 2025")
        .order_by("pk")
        .values_list("date_fin", flat=True)[:2]
    )
    return len(fins) == 1 and fins[0] < timezone.now()


@require_safe
def robots_txt(request):
    # Ne pas bloquer les pages privées dans robots.txt : les robots conformes
    # doivent pouvoir lire leur noindex, qui ne remplace jamais l'authentification.
    lignes = [
        "User-agent: *",
        "Allow: /",
        "",
        f"Sitemap: {url_publique('sitemap_xml')}",
        "",
    ]
    return HttpResponse("\n".join(lignes), content_type="text/plain; charset=utf-8")


@require_safe
def sitemap_xml(request):
    racine = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for nom in PAGES_PUBLIQUES:
        if nom == "annale_2025" and not annale_2025_disponible():
            continue
        noeud = ElementTree.SubElement(racine, "url")
        ElementTree.SubElement(noeud, "loc").text = url_publique(nom)

    # La liste est légère et ne contient aucune URL dépendant d'un utilisateur.
    contenu = ElementTree.tostring(racine, encoding="utf-8", xml_declaration=True)
    return HttpResponse(contenu, content_type="application/xml; charset=utf-8")
