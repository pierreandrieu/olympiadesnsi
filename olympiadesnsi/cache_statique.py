"""Cache HTTP des ressources publiques, sans cache des pages Django."""
from django.conf import settings


def entetes_ressources_statiques(entetes, chemin, url):
    """Les ressources tierces et les images non versionnées changent rarement."""
    if not settings.DEBUG and url.startswith(("/static/vendor/", "/static/images/")):
        entetes["Cache-Control"] = "max-age=3600, public"


class CacheStatiqueVersionne:
    """Prolonge le cache uniquement pour une URL statique du déploiement courant."""

    def __init__(self, reponse_suivante):
        self.reponse_suivante = reponse_suivante

    def __call__(self, request):
        reponse = self.reponse_suivante(request)
        if (
            settings.DEBUG
            or request.method not in ("GET", "HEAD")
            or not request.path_info.startswith(settings.STATIC_URL)
            or reponse.status_code not in (200, 304)
            or not settings.STATIC_VERSION
            or settings.STATIC_VERSION == "dev"
            or request.GET.getlist("v") != [settings.STATIC_VERSION]
        ):
            return reponse

        # WhiteNoise fournit déjà un cache public et des validateurs HTTP.
        # Ne jamais transformer une réponse privée, non cachable ou une erreur.
        directives = {
            directive.strip().split("=", 1)[0].lower()
            for directive in reponse.get("Cache-Control", "").split(",")
        }
        if (
            "public" in directives
            and not directives.intersection({"private", "no-store", "no-cache"})
            and reponse.has_header("ETag")
            and not reponse.cookies
        ):
            # L'URL comporte la version du déploiement, mais n'est pas
            # réellement immuable : le serveur ne conserve pas les anciens fichiers.
            # Remplacer explicitement max-age, en conservant les autres directives.
            entetes = [
                directive.strip()
                for directive in reponse["Cache-Control"].split(",")
                if directive.strip().lower().split("=", 1)[0] != "max-age"
            ]
            reponse["Cache-Control"] = ", ".join([*entetes, "max-age=604800"])
        return reponse
