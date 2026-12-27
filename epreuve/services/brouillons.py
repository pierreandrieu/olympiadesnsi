"""Brouillon indépendant de la copie soumise, avec contrôle de concurrence."""

from django.db import transaction

from epreuve.models import UserEpreuve, UserExercice
from epreuve.services.soumissions import SoumissionHorsDelai


class BrouillonConcurrent(Exception):
    pass


@transaction.atomic
def enregistrer_brouillon(epreuve, participant, exercice_id, code, revision):
    rendu = UserExercice.objects.select_for_update(of=("self",)).get(
        participant=participant, exercice_id=exercice_id,
        exercice__epreuve=epreuve, exercice__code_a_soumettre="python",
    )
    if epreuve.pas_commencee() or epreuve.est_close():
        raise SoumissionHorsDelai
    if epreuve.temps_limite:
        participation = UserEpreuve.objects.filter(
            participant=participant, epreuve=epreuve,
        ).first()
        if not participation or not participation.temps_restant():
            raise SoumissionHorsDelai
    if rendu.revision_brouillon != revision:
        raise BrouillonConcurrent
    # Aucune écriture si le code est déjà conservé.
    if code != (rendu.code_brouillon if rendu.code_brouillon is not None else (rendu.code_participant or "")):
        rendu.code_brouillon = code
        rendu.revision_brouillon += 1
        rendu.save(update_fields=["code_brouillon", "revision_brouillon"])
    return rendu.revision_brouillon
