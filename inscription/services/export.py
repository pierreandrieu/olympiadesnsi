"""Exporte les inscriptions d’une édition et les identifiants des annales."""

import csv
from io import BytesIO, StringIO
from django.db.models import Prefetch
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth.models import User

from epreuve.models import Epreuve
from inscription.models import (
    InscriptionAnnales,
    InscriptionOlympiades,
    InscriptionOlympiadesGroupe,
)
from inscription.services.olympiades import generer_csv_epreuve_ecrite_depuis_inscription
from login.activation import csv_acces_equipes
from participants.models import ParticipantEstDansGroupe


def exporter_inscriptions(epreuve_id: int, organisateur: User) -> str | None:
    epreuve = Epreuve.pour_comite(organisateur).filter(pk=epreuve_id).first()
    if epreuve is None:
        return None

    tampon = StringIO()
    redacteur = csv.writer(tampon, delimiter=";")
    redacteur.writerow(
        [
            "nom_etablissement",
            "commune_etablissement",
            "uai",
            "mail_etablissement",
            "nom_enseignant",
            "mail_enseignant",
            "nb_candidats_ecrit",
            "nb_equipes_pratique",
        ]
    )
    redacteur.writerows(InscriptionOlympiades.lignes_export(epreuve))
    return tampon.getvalue()


def exporter_identifiants_annales(inscription: InscriptionAnnales) -> BytesIO:
    """Produit un CSV par groupe, y compris si le groupe est vide."""
    groupes = inscription.groupes_associes.order_by("pk").prefetch_related(
        Prefetch(
            "membres",
            queryset=ParticipantEstDansGroupe.objects.select_related("utilisateur").order_by("pk"),
        )
    )
    tampon_zip = BytesIO()
    with ZipFile(tampon_zip, "w", ZIP_DEFLATED) as archive:
        for index, groupe in enumerate(groupes, start=1):
            archive.writestr(
                f"annales_{inscription.epreuve_id}_groupe_{index:03d}.csv",
                csv_acces_equipes((membre.utilisateur for membre in groupe.membres.all())),
            )
    tampon_zip.seek(0)
    return tampon_zip


def exporter_identifiants_olympiades(inscription: InscriptionOlympiades) -> BytesIO:
    groupes = (
        inscription.groupes_associes.filter(
            type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
        )
        .select_related("groupe")
        .prefetch_related(
            Prefetch(
                "groupe__membres",
                queryset=ParticipantEstDansGroupe.objects.select_related("utilisateur").order_by(
                    "pk"
                ),
            )
        )
        .order_by("numero")
    )
    tampon_zip = BytesIO()
    with ZipFile(tampon_zip, "w", ZIP_DEFLATED) as archive:
        archive.writestr(
            f"{inscription.code_uai}_anonymat_epreuve_ecrite.csv",
            generer_csv_epreuve_ecrite_depuis_inscription(inscription=inscription),
        )
        for lien in groupes:
            archive.writestr(
                f"{inscription.code_uai}_identifiants_pratique_{lien.numero:03d}.csv",
                csv_acces_equipes((membre.utilisateur for membre in lien.groupe.membres.all())),
            )
    tampon_zip.seek(0)
    return tampon_zip
