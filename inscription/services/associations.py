"""Associe les codes écrits aux équipes pratiques d'une même inscription."""

from collections import Counter
from hashlib import sha256
import json

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from epreuve.models import UserEpreuve
from inscription.models import (
    AnonymatEpreuveEcrite,
    InscriptionOlympiades,
    InscriptionOlympiadesGroupe,
)

TAILLE_MAX_EQUIPE = 3


def _charger_participations_et_codes(inscription):
    groupes = inscription.groupes_associes.filter(
        type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
    ).values("groupe_id")
    equipes = list(
        UserEpreuve.objects.filter(
            epreuve_id=inscription.epreuve_id,
            participant__appartenances__groupe_id__in=groupes,
        )
        .values("id", "participant__username")
        .order_by("participant__username", "id")
        .distinct()
    )
    codes = list(inscription.anonymats_ecrits.filter(actif=True).order_by("numero"))
    return equipes, codes


def _version(equipes, codes):
    contenu = (
        sorted(equipe["id"] for equipe in equipes),
        [(code.pk, code.participation_pratique_id) for code in codes],
    )
    return sha256(repr(contenu).encode("utf-8")).hexdigest()


def preparer_associations(inscription: InscriptionOlympiades) -> dict:
    equipes, codes = _charger_participations_et_codes(inscription)
    destinations = {equipe["id"]: [] for equipe in equipes}
    sans_equipe = []
    for code in codes:
        carte = {"id": code.pk, "texte": f"{inscription.code_uai}{code.numero:03d}"}
        destinations.get(code.participation_pratique_id, sans_equipe).append(carte)

    return {
        "equipes": [{**equipe, "codes": destinations[equipe["id"]]} for equipe in equipes],
        "sans_equipe": sans_equipe,
        "version": _version(equipes, codes),
        "taille_max_equipe": TAILLE_MAX_EQUIPE,
    }


@transaction.atomic
def enregistrer_associations(inscription: InscriptionOlympiades, formulaire) -> None:
    inscription = InscriptionOlympiades.objects.select_for_update().get(pk=inscription.pk)
    equipes, codes = _charger_participations_et_codes(inscription)
    if formulaire.get("version") != _version(equipes, codes):
        raise ValidationError(
            "Les codes ou les associations ont changé. Vérifiez le tableau avant de réessayer."
        )

    destinations = {str(equipe["id"]): equipe["id"] for equipe in equipes}
    code_ids = {str(code.pk) for code in codes}
    valeur = formulaire.get("associations", "")
    if len(valeur) > 40000:
        raise ValidationError("Le tableau d’associations est trop grand.")
    try:
        saisies = json.loads(valeur)
    except ValueError as erreur:
        raise ValidationError("Le tableau des associations est invalide.") from erreur
    if not isinstance(saisies, dict) or saisies.keys() != code_ids:
        raise ValidationError("Le tableau ne correspond pas aux codes écrits de cette inscription.")

    # Deux inscriptions partageant exceptionnellement un compte ne peuvent pas dépasser le quota ensemble.
    equipes_verrouillees = list(
        UserEpreuve.objects.select_for_update()
        .filter(pk__in=destinations.values())
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    effectifs = Counter(
        dict(
            AnonymatEpreuveEcrite.objects.filter(
                actif=True,
                participation_pratique_id__in=equipes_verrouillees,
            )
            .exclude(inscription=inscription)
            .values("participation_pratique")
            .annotate(nombre=Count("pk"))
            .values_list("participation_pratique", "nombre")
        )
    )
    equipes_disponibles = set(equipes_verrouillees)
    modifications = []
    for code in codes:
        valeur_equipe = saisies[str(code.pk)]
        if not isinstance(valeur_equipe, str):
            raise ValidationError("L’association d’un code écrit est invalide.")
        destination = destinations.get(valeur_equipe)
        if valeur_equipe and destination not in equipes_disponibles:
            raise ValidationError(
                "Un code ne peut être associé qu’à une équipe de cette inscription."
            )
        if destination is not None:
            effectifs[destination] += 1
            if effectifs[destination] > TAILLE_MAX_EQUIPE:
                raise ValidationError("Une équipe peut recevoir au maximum trois codes de l’écrit.")
        if destination != code.participation_pratique_id:
            code.participation_pratique_id = destination
            modifications.append(code)

    AnonymatEpreuveEcrite.objects.bulk_update(modifications, ["participation_pratique"])
    inscription.associations_confirmees_le = timezone.now()
    inscription.save(update_fields=["associations_confirmees_le"])
