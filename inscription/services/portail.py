"""Charge les inscriptions et leurs effectifs pour le portail enseignant."""

from django.db.models import Count, Prefetch, Q

from epreuve.models import Epreuve
from inscription.models import (
    InscriptionAnnales,
    InscriptionOlympiades,
    InscriptionOlympiadesGroupe,
)


def inscriptions_concours(epreuve: Epreuve, email_enseignant: str) -> list:
    inscriptions = list(
        InscriptionOlympiades.objects.filter(epreuve=epreuve, email_enseignant=email_enseignant)
        .select_related("etablissement")
        .annotate(nb_codes_associes=Count(
            "anonymats_ecrits", filter=Q(anonymats_ecrits__actif=True,
                anonymats_ecrits__participation_pratique__isnull=False), distinct=True,
        ))
        .prefetch_related(
            Prefetch(
                "groupes_associes",
                queryset=InscriptionOlympiadesGroupe.pratiques_avec_effectif(),
                to_attr="groupes_pratique",
            )
        )
        .order_by("etablissement__nom")
    )
    for inscription in inscriptions:
        inscription.nb_equipes_pratique_total = sum(
            lien.nombre_equipes for lien in inscription.groupes_pratique
        )

    return inscriptions


def preparer_inscriptions_portail(epreuve: Epreuve, email_enseignant: str) -> dict:
    inscriptions = inscriptions_concours(epreuve, email_enseignant)
    inscriptions_annales = list(
        InscriptionAnnales.objects.filter(epreuve=epreuve, email_enseignant=email_enseignant)
        .select_related("epreuve")
        .annotate(
            nb_equipes_total=Count("groupes_associes__membres"),
            nb_lots=Count("groupes_associes", distinct=True),
        )
        .order_by("-date_maj")
    )

    return {"inscriptions": inscriptions, "inscriptions_annales": inscriptions_annales}
