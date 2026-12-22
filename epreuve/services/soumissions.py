"""Contrôle et enregistre une soumission d'équipe."""

from django.contrib.auth.models import User
from django.db import transaction

from epreuve.models import Epreuve, UserExercice
from epreuve.services.ouverture import temps_restant_a_ouverture
from epreuve.utils import est_valide_reponse_jeu_de_test


class SoumissionHorsDelai(Exception):
    """L'épreuve est fermée ou le temps de l'équipe est écoulé."""


class LimiteSoumissionsAtteinte(Exception):
    """L'équipe a déjà utilisé toutes ses tentatives pour l'exercice."""


@transaction.atomic
def enregistrer_soumission(
    epreuve: Epreuve,
    participant: User,
    exercice_id: int,
    code_soumis: str,
    solution_instance: str,
) -> dict[str, bool | int | str]:
    rendu = (
        UserExercice.objects.select_for_update(of=("self",))
        .select_related("exercice", "jeu_de_test")
        .get(participant=participant, exercice_id=exercice_id, exercice__epreuve=epreuve)
    )
    # Vérifie les délais après l'obtention du verrou : une autre tentative a pu nous faire attendre.
    if epreuve.pas_commencee() or epreuve.est_close():
        raise SoumissionHorsDelai

    temps_restant = temps_restant_a_ouverture(epreuve, participant)
    if epreuve.temps_limite and (temps_restant is None or temps_restant < 1):
        raise SoumissionHorsDelai

    exercice = rendu.exercice
    if rendu.nb_soumissions >= exercice.nombre_max_soumissions:
        raise LimiteSoumissionsAtteinte

    rendu.code_participant = code_soumis
    rendu.solution_instance_participant = solution_instance
    rendu.nb_soumissions += 1
    rendu.save(
        update_fields=["code_participant", "solution_instance_participant", "nb_soumissions"]
    )

    resultat = {
        "success": True,
        "nb_soumissions_restantes": exercice.nombre_max_soumissions - rendu.nb_soumissions,
        "code_enregistre": code_soumis,
        "reponse_jeu_de_test_enregistree": solution_instance,
    }
    if exercice.avec_jeu_de_test:
        jeu = rendu.jeu_de_test
        resultat["reponse_valide"] = jeu is not None and est_valide_reponse_jeu_de_test(
            solution_instance, jeu.reponse
        )
        resultat["code_requis"] = exercice.code_a_soumettre != "aucun"

    return resultat
