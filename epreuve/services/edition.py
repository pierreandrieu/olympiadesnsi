"""Enregistre le formulaire de création ou de modification d'une épreuve."""

from typing import TYPE_CHECKING

from django.contrib.auth.models import User
from django.db import transaction

from epreuve.models import Epreuve

if TYPE_CHECKING:
    from epreuve.forms import EpreuveForm


@transaction.atomic
def enregistrer_formulaire_epreuve(
    formulaire: "EpreuveForm", referent: User, nouvelle: bool, ordre_exercices: list[str]
) -> Epreuve:
    epreuve = formulaire.save(commit=False)
    if nouvelle:
        epreuve.referent = referent
    epreuve.save()
    formulaire.save_m2m()
    epreuve.reordonner_exercices(ordre_exercices)

    if nouvelle:
        epreuve.ajouter_au_comite(referent)
    if epreuve.inscription_externe:
        epreuve.mettre_a_jour_domaines(formulaire.cleaned_data.get("domaines_autorises", ""))

    return epreuve
