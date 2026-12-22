"""Exporte les inscriptions d'une édition au format CSV."""

import csv
from io import StringIO

from django.contrib.auth.models import User

from epreuve.models import Epreuve
from inscription.models import InscriptionOlympiades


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
