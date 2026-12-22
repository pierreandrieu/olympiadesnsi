"""Prépare, enregistre et exporte les épreuves de l'intranet."""

import csv
from io import StringIO
from typing import TYPE_CHECKING

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, JeuDeTest, UserEpreuve
from inscription.models import InscriptionOlympiades
from intranet.classesdict import EpreuveDict

if TYPE_CHECKING:
    from epreuve.forms import EpreuveForm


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


@transaction.atomic
def importer_epreuve(referent: User, donnees: EpreuveDict) -> Epreuve:
    nouvelle_epreuve: Epreuve = Epreuve.objects.create(
        nom=f"import de {donnees['nom']}",
        date_debut=donnees['date_debut'],
        date_fin=donnees['date_fin'],
        duree=donnees.get('duree'),
        referent=referent,
        exercices_un_par_un=donnees.get('exercices_un_par_un', False),
        temps_limite=donnees.get('temps_limite', False),
        inscription_externe=False,
    )

    nouvelle_epreuve.ajouter_au_comite(referent)

    for donnees_exercice in donnees.get('exercices', []):
        nouvel_exercice: Exercice = Exercice.objects.create(
            epreuve=nouvelle_epreuve,
            auteur=referent,
            titre=donnees_exercice['titre'],
            bareme=donnees_exercice.get('bareme'),
            type_exercice=donnees_exercice.get('type_exercice', 'programmation'),
            enonce=donnees_exercice.get('enonce'),
            enonce_code=donnees_exercice.get('enonce_code'),
            avec_jeu_de_test=donnees_exercice.get('avec_jeu_de_test', False),
            separateur_jeu_test=donnees_exercice.get('separateur_jeu_test'),
            separateur_reponse_jeudetest=donnees_exercice.get('separateur_reponse_jeudetest'),
            retour_en_direct=donnees_exercice.get('retour_en_direct', False),
            code_a_soumettre=donnees_exercice.get('code_a_soumettre', "python"),
            nombre_max_soumissions=donnees_exercice.get('nombre_max_soumissions', 50)
        )

        if nouvel_exercice.avec_jeu_de_test:
            for jeu in donnees_exercice.get('jeux_de_test', []):
                JeuDeTest.objects.create(
                    exercice=nouvel_exercice,
                    instance=jeu['instance'],
                    reponse=jeu['reponse']
                )

    return nouvelle_epreuve


def exporter_inscriptions(epreuve_id: int, organisateur: User) -> str | None:
    epreuve = Epreuve.pour_comite(organisateur).filter(pk=epreuve_id).first()
    if epreuve is None:
        return None

    tampon = StringIO()
    redacteur = csv.writer(tampon, delimiter=";")
    redacteur.writerow([
        "nom_etablissement",
        "commune_etablissement",
        "uai",
        "mail_etablissement",
        "nom_enseignant",
        "mail_enseignant",
        "nb_candidats_ecrit",
        "nb_equipes_pratique",
    ])
    redacteur.writerows(InscriptionOlympiades.lignes_export(epreuve))
    return tampon.getvalue()
