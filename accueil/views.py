from django.conf import settings
from django.views.decorators.http import require_GET
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django_ratelimit.decorators import ratelimit

from accueil.utils import get_epreuves_publiques_info


@ratelimit(key='ip', rate='5/s', method='GET', block=True)
@ratelimit(key='ip', rate='150/m', method='GET', block=True)
@ratelimit(key='ip', rate='5000/h', method='GET', block=True)
def home(request: HttpRequest) -> HttpResponse:
    return render(request, 'accueil/accueil.html')


@ratelimit(key='ip', rate='5/s', method='GET', block=True)
@ratelimit(key='ip', rate='150/m', method='GET', block=True)
@ratelimit(key='ip', rate='5000/h', method='GET', block=True)
def about(request: HttpRequest) -> HttpResponse:
    return render(request, 'accueil/about.html')


@require_GET
def nouveautes(request: HttpRequest) -> HttpResponse:
    return render(request, "accueil/nouveautes.html")


@require_GET
def donnees_personnelles(request: HttpRequest) -> HttpResponse:
    # N'afficher que les éléments institutionnels expressément renseignés.
    informations = {
        cle: getattr(settings, "OLYMPIADES_DONNEES_" + cle.upper(), "").strip()
        for cle in ("responsable", "dpd", "hebergement", "prestataires", "bases", "conservation", "date")
    }
    return render(request, "accueil/donnees_personnelles.html", {
        "informations": informations,
        "sauvegardes_actives": getattr(settings, "OLYMPIADES_DONNEES_SAUVEGARDES_ACTIVES", False),
        "notice_complete": getattr(settings, "OLYMPIADES_DONNEES_VALIDEE", False) and all(informations.values()),
    })
