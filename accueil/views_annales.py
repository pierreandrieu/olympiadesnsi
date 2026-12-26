import os

from django.db.models import OuterRef, Subquery
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django_ratelimit.decorators import ratelimit

from epreuve.models import Epreuve, JeuDeTest


@ratelimit(key='ip', rate='5/s', method='GET', block=True)
@ratelimit(key='ip', rate='150/m', method='GET', block=True)
@ratelimit(key='ip', rate='5000/h', method='GET', block=True)
def annale_2025(request: HttpRequest) -> HttpResponse:
    # Seul le sujet historique explicitement autorisé est publié.
    try:
        epreuve = Epreuve.objects.only("id", "nom", "date_fin").get(nom="Olympiades NSI 2025")
    except (Epreuve.DoesNotExist, Epreuve.MultipleObjectsReturned):
        raise Http404("Sujet indisponible.")
    if epreuve.date_fin >= timezone.now():
        raise Http404("Sujet indisponible.")

    # La publication des instances historiques est une décision explicite.
    jeux_publics = os.getenv("OLYMPIADES_ANNALE_JEUX_PUBLICS", "0") == "1"
    exercices = epreuve.exercices_ordonnes()
    champs = ["titre", "enonce", "enonce_code"]
    if jeux_publics:
        # Un exemple stable par exercice, en une seule requête SQL.
        # Ne sélectionner ni les réponses attendues ni les rendus des candidats.
        premier_jeu = JeuDeTest.objects.filter(
            exercice_id=OuterRef("pk"), exercice__avec_jeu_de_test=True,
        ).exclude(instance="").order_by("pk").values("instance")[:1]
        exercices = exercices.annotate(jeu_public=Subquery(premier_jeu))
        champs.append("jeu_public")
    return render(request, "accueil/annale.html", {
        "exercices": exercices.values(*champs),
        "jeux_publics": jeux_publics,
        "console_annale_url": os.getenv("OLYMPIADES_CONSOLE_ANNALE_URL", ""),
    })
