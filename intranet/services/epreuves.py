"""Prépare la liste des épreuves pour l'espace participant."""

from django.contrib.auth.models import User
from django.utils import timezone

from epreuve.models import Epreuve, UserEpreuve


def classer_epreuves_participant(participant: User) -> dict[str, list[Epreuve]]:
    instant = timezone.now()
    classement = {
        "epreuves_en_cours": [],
        "epreuves_a_venir": [],
        "epreuves_terminees": [],
    }

    for participation in UserEpreuve.pour_participant(participant):
        epreuve = participation.epreuve
        if instant < epreuve.date_debut:
            classement["epreuves_a_venir"].append(epreuve)
        elif participation.est_terminee_a(instant):
            classement["epreuves_terminees"].append(epreuve)
        else:
            classement["epreuves_en_cours"].append(epreuve)

    return classement
