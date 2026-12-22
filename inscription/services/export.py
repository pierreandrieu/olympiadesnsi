"""Exporte les inscriptions d’une édition et les identifiants des annales."""

import csv
from io import BytesIO, StringIO
from itertools import groupby
from operator import itemgetter
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth.models import User

from epreuve.models import Epreuve
from inscription.models import InscriptionAnnales, InscriptionOlympiades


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
    lignes = inscription.groupes_associes.order_by("pk", "membres__pk").values_list(
        "pk",
        "membres__utilisateur__username",
    )
    tampon_zip = BytesIO()
    with ZipFile(tampon_zip, "w", ZIP_DEFLATED) as archive:
        for index, (_, membres) in enumerate(groupby(lignes, key=itemgetter(0)), start=1):
            tampon_csv = StringIO()
            redacteur = csv.writer(tampon_csv, delimiter=";")
            redacteur.writerow(["username"])
            redacteur.writerows((username,) for _, username in membres if username is not None)
            archive.writestr(
                f"annales_{inscription.epreuve_id}_groupe_{index:03d}.csv",
                tampon_csv.getvalue(),
            )
    tampon_zip.seek(0)
    return tampon_zip
