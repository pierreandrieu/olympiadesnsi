from django.conf import settings
from django.http import HttpResponse
from django.template.loader import get_template
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.shortcuts import render
from django_ratelimit.exceptions import Ratelimited


def erreur_http(code, titre, message):
    # Pas de contexte utilisateur, de requête DB ou de données d'exception.
    html = get_template("olympiadesnsi/erreur_http.html").render({
        "code": code, "titre": titre, "message": message,
        "STATIC_VERSION": settings.STATIC_VERSION,
    })
    reponse = HttpResponse(html, status=code)
    reponse["Cache-Control"] = "no-store"
    reponse["Referrer-Policy"] = "no-referrer"
    return reponse


def erreur_400(request, exception):
    return erreur_http(400, "Requête incorrecte", "La requête n'a pas pu être comprise.")


def erreur_403(request, exception):
    if isinstance(exception, Ratelimited):
        return ratelimited_error(request, exception)
    return erreur_http(403, "Accès refusé", "Vous n'avez pas les droits nécessaires pour accéder à cette page.")


def erreur_csrf(request, reason=""):
    return erreur_http(403, "La demande n'a pas pu être validée", "Revenez au formulaire, rechargez la page et réessayez. Aucune action n'a été effectuée.")


def erreur_404(request, exception):
    return erreur_http(404, "Page introuvable", "Cette page n'existe plus ou le lien est incorrect.")


def erreur_500(request):
    return erreur_http(500, "Une erreur est survenue", "Le serveur a rencontré un problème. Nous vous invitons à réessayer dans quelques instants.")


def ratelimited_error(request, exception=None):
    return erreur_http(429, "Trop de requêtes", "Patientez quelques instants avant de réessayer.")


@never_cache
@require_GET
def diagnostic_client(request):
    return render(request, "olympiadesnsi/diagnostic.html")
