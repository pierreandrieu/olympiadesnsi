"""Importe une épreuve, ses exercices et ses jeux de test depuis un export JSON."""

from typing import List, Optional, TypedDict

from django.contrib.auth.models import User
from django.db import transaction

from epreuve.models import Epreuve, Exercice, JeuDeTest


class JeuDeTestDict(TypedDict):
    instance: str
    reponse: str


class ExerciceDict(TypedDict, total=False):
    titre: str
    bareme: Optional[int]
    type_exercice: str
    enonce: Optional[str]
    enonce_code: Optional[str]
    avec_jeu_de_test: bool
    separateur_jeu_test: Optional[str]
    separateur_reponse_jeudetest: Optional[str]
    retour_en_direct: bool
    code_a_soumettre: str
    nombre_max_soumissions: int
    jeux_de_test: List[JeuDeTestDict]


class EpreuveDict(TypedDict):
    nom: str
    code: str
    date_debut: str
    date_fin: str
    duree: Optional[int]
    exercices_un_par_un: bool
    temps_limite: bool
    exercices: List[ExerciceDict]


@transaction.atomic
def importer_epreuve(referent: User, donnees: EpreuveDict) -> Epreuve:
    nouvelle_epreuve: Epreuve = Epreuve.objects.create(
        nom=f"import de {donnees['nom']}",
        date_debut=donnees["date_debut"],
        date_fin=donnees["date_fin"],
        duree=donnees.get("duree"),
        referent=referent,
        exercices_un_par_un=donnees.get("exercices_un_par_un", False),
        temps_limite=donnees.get("temps_limite", False),
        inscription_externe=False,
    )

    nouvelle_epreuve.ajouter_au_comite(referent)

    for donnees_exercice in donnees.get("exercices", []):
        nouvel_exercice: Exercice = Exercice.objects.create(
            epreuve=nouvelle_epreuve,
            auteur=referent,
            titre=donnees_exercice["titre"],
            bareme=donnees_exercice.get("bareme"),
            type_exercice=donnees_exercice.get("type_exercice", "programmation"),
            enonce=donnees_exercice.get("enonce"),
            enonce_code=donnees_exercice.get("enonce_code"),
            avec_jeu_de_test=donnees_exercice.get("avec_jeu_de_test", False),
            separateur_jeu_test=donnees_exercice.get("separateur_jeu_test"),
            separateur_reponse_jeudetest=donnees_exercice.get("separateur_reponse_jeudetest"),
            retour_en_direct=donnees_exercice.get("retour_en_direct", False),
            code_a_soumettre=donnees_exercice.get("code_a_soumettre", "python"),
            nombre_max_soumissions=donnees_exercice.get("nombre_max_soumissions", 50),
        )

        if nouvel_exercice.avec_jeu_de_test:
            for jeu in donnees_exercice.get("jeux_de_test", []):
                JeuDeTest.objects.create(
                    exercice=nouvel_exercice, instance=jeu["instance"], reponse=jeu["reponse"]
                )

    return nouvelle_epreuve
