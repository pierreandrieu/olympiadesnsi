"""Importe un export des inscriptions dans l'épreuve historique correspondante."""

import csv
from itertools import chain
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from epreuve.models import Epreuve
from inscription.forms import InscriptionOlympiadesForm
from inscription.models import Etablissement, InscriptionOlympiades


CHAMPS_FORMULAIRE = {
    "uai": "code_uai",
    "nom_etablissement": "nom_etablissement",
    "commune_etablissement": "commune",
    "mail_etablissement": "email_etablissement",
    "nom_enseignant": "nom_enseignant",
    "nb_candidats_ecrit": "nb_candidats_ecrit",
    "nb_equipes_pratique": "nb_equipes_pratique",
}
COLONNES_ATTENDUES = set(CHAMPS_FORMULAIRE) | {"mail_enseignant"}


def lire_inscriptions(chemin):
    inscriptions = {}
    etablissements = {}

    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        entete = fichier.readline()
        separateur = next(
            (
                separateur
                for separateur in (";", ",", "\t")
                if COLONNES_ATTENDUES.issubset(
                    champ.strip() for champ in next(csv.reader([entete], delimiter=separateur))
                )
            ),
            None,
        )
        if separateur is None:
            raise CommandError("En-tête CSV incompatible avec l'export des Olympiades.")

        lecteur = csv.DictReader(chain([entete], fichier), delimiter=separateur, strict=True)
        lecteur.fieldnames = [champ.strip() for champ in lecteur.fieldnames]
        if len(set(lecteur.fieldnames)) != len(lecteur.fieldnames):
            raise CommandError("Le CSV contient deux colonnes de même nom.")

        for ligne in lecteur:
            numero = lecteur.line_num
            if None in ligne or any(ligne[colonne] is None for colonne in COLONNES_ATTENDUES):
                raise CommandError(f"Ligne {numero} : nombre de colonnes incorrect.")

            formulaire = InscriptionOlympiadesForm(
                {champ: ligne[colonne] for colonne, champ in CHAMPS_FORMULAIRE.items()}
            )
            if not formulaire.is_valid():
                details = " ".join(
                    f"{champ} : {' '.join(erreurs)}"
                    for champ, erreurs in formulaire.errors.items()
                )
                raise CommandError(f"Ligne {numero} : {details}")

            donnees = formulaire.cleaned_data
            uai = donnees["code_uai"]
            etablissement = {
                "nom": donnees["nom_etablissement"],
                "commune": donnees["commune"],
                "email": donnees["email_etablissement"],
            }
            email = ligne["mail_enseignant"].strip().lower()
            valeurs = {
                "nom_enseignant": donnees["nom_enseignant"],
                "nb_candidats_ecrit": donnees["nb_candidats_ecrit"],
                "nb_equipes_pratique": donnees["nb_equipes_pratique"],
            }

            try:
                Etablissement(code_uai=uai, **etablissement).full_clean(validate_unique=False)
                for nom_champ, valeur in (
                    ("email_enseignant", email),
                    ("nom_enseignant", valeurs["nom_enseignant"]),
                ):
                    InscriptionOlympiades._meta.get_field(nom_champ).clean(valeur, None)
            except ValidationError as erreur:
                raise CommandError(f"Ligne {numero} : {' '.join(erreur.messages)}") from erreur

            if etablissements.setdefault(uai, etablissement) != etablissement:
                raise CommandError(f"Ligne {numero} : données contradictoires pour l'UAI {uai}.")
            if inscriptions.setdefault((uai, email), valeurs) != valeurs:
                raise CommandError(f"Ligne {numero} : deux inscriptions différentes pour le même enseignant et UAI.")

    return etablissements, inscriptions


class Command(BaseCommand):
    help = "Importe un CSV d'inscriptions historiques. Simulation par défaut."

    def add_arguments(self, parser):
        parser.add_argument("csv", type=Path)
        parser.add_argument("--epreuve-id", type=int, required=True, help="ID de l'épreuve historique")
        parser.add_argument("--appliquer", action="store_true", help="Enregistre les données")

    @transaction.atomic
    def handle(self, *args, **options):
        identifiant = options["epreuve_id"]
        if identifiant == getattr(settings, "OLYMPIADES_EPREUVE_ID", None):
            raise CommandError("Choisis l'épreuve historique : cet ID est celui de l'édition courante.")
        try:
            epreuve = Epreuve.objects.get(pk=identifiant)
        except Epreuve.DoesNotExist as erreur:
            raise CommandError(f"Épreuve introuvable : {identifiant}.") from erreur

        try:
            etablissements, inscriptions = lire_inscriptions(options["csv"])
        except (OSError, UnicodeError, csv.Error) as erreur:
            raise CommandError(f"Lecture du CSV impossible : {erreur}") from erreur

        self.stdout.write(f"Épreuve historique : {epreuve.pk} — {epreuve.nom}")
        nouveaux_etablissements = 0
        nouvelles_inscriptions = 0
        appliquer = options["appliquer"]
        etablissements_en_base = Etablissement.objects.in_bulk(etablissements, field_name="code_uai")

        for uai, valeurs in etablissements.items():
            if uai not in etablissements_en_base:
                nouveaux_etablissements += 1
                if appliquer:
                    etablissements_en_base[uai], _ = Etablissement.objects.get_or_create(
                        code_uai=uai, defaults=valeurs
                    )

        existantes = {
            (uai, email.lower())
            for uai, email in InscriptionOlympiades.objects.filter(
                epreuve=epreuve, etablissement__code_uai__in=etablissements
            ).values_list("etablissement__code_uai", "email_enseignant")
        }
        for (uai, email), valeurs in inscriptions.items():
            if (uai, email) in existantes:
                continue
            nouvelles_inscriptions += 1
            if appliquer:
                InscriptionOlympiades.objects.get_or_create(
                    epreuve=epreuve,
                    etablissement=etablissements_en_base[uai],
                    email_enseignant=email,
                    defaults={"code_uai": uai, **valeurs},
                )

        mode = "Import effectué" if appliquer else "Simulation"
        self.stdout.write(
            f"{mode} — {nouveaux_etablissements} nouvel/nouveaux établissement(s), "
            f"{nouvelles_inscriptions} nouvelle(s) inscription(s) historique(s), "
            f"{len(inscriptions) - nouvelles_inscriptions} inscription(s) déjà présente(s)."
        )
