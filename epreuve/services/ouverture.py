"""Charge et initialise en lot les exercices d'une équipe."""

from collections import defaultdict
from random import choice

from django.contrib.auth.models import User
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, JeuDeTest, UserEpreuve, UserExercice
from epreuve.services.enonces import nettoyer_enonce


def temps_restant_a_ouverture(epreuve: Epreuve, participant: User) -> int | None:
    participation, _ = UserEpreuve.objects.get_or_create(participant=participant, epreuve=epreuve)
    if participation.debut_epreuve is None:
        debut = timezone.now()
        passages = UserEpreuve.objects.filter(pk=participation.pk, debut_epreuve__isnull=True)
        if passages.update(debut_epreuve=debut):
            participation.debut_epreuve = debut
        else:
            participation.refresh_from_db(fields=["debut_epreuve"])

    if not epreuve.temps_limite:
        return None

    participation.epreuve = epreuve
    return participation.temps_restant()


def _attribuer_jeux_manquants(a_completer: list[UserExercice]) -> bool:
    """Retourne faux si une autre ouverture a déjà attribué au moins un jeu."""
    if not a_completer:
        return True

    jeux_par_exercice = defaultdict(list)
    jeux = JeuDeTest.objects.filter(exercice_id__in=[rendu.exercice_id for rendu in a_completer])
    for jeu in jeux.only("exercice_id", "instance", "reponse"):
        jeux_par_exercice[jeu.exercice_id].append(jeu)

    a_enregistrer = []
    for rendu in a_completer:
        jeux_disponibles = jeux_par_exercice[rendu.exercice_id]
        if jeux_disponibles:
            rendu.jeu_de_test = choice(jeux_disponibles)
            a_enregistrer.append(rendu)

    if not a_enregistrer:
        return True

    rendus_sans_jeu = UserExercice.objects.filter(jeu_de_test__isnull=True)
    return rendus_sans_jeu.bulk_update(a_enregistrer, ["jeu_de_test"]) == len(a_enregistrer)


def preparer_exercices_participant(epreuve: Epreuve, participant: User) -> list[dict[str, object]]:
    exercices = list(epreuve.exercices_ordonnes())
    rendus = UserExercice.objects.filter(
        participant=participant, exercice__epreuve=epreuve
    ).select_related(
        "jeu_de_test",
    )
    rendus_par_exercice = {rendu.exercice_id: rendu for rendu in rendus}
    manquants = [
        UserExercice(participant=participant, exercice=exercice)
        for exercice in exercices
        if exercice.pk not in rendus_par_exercice
    ]
    if manquants:
        UserExercice.objects.bulk_create(manquants, ignore_conflicts=True)
        rendus_par_exercice = {rendu.exercice_id: rendu for rendu in rendus.all()}

    sans_jeu = [
        rendus_par_exercice[exercice.pk]
        for exercice in exercices
        if exercice.avec_jeu_de_test and rendus_par_exercice[exercice.pk].jeu_de_test_id is None
    ]
    if not _attribuer_jeux_manquants(sans_jeu):
        rendus_par_exercice = {rendu.exercice_id: rendu for rendu in rendus.all()}

    if epreuve.exercices_un_par_un and exercices:
        # Le parcours historique présente le dernier exercice incomplet.
        exercices_a_terminer = [
            exercice
            for exercice in exercices
            if not rendus_par_exercice[exercice.pk].solution_instance_participant
            or not rendus_par_exercice[exercice.pk].code_participant
        ]
        exercices = [(exercices_a_terminer or exercices)[-1]]

    return [_donnees_exercice(exercice, rendus_par_exercice[exercice.pk]) for exercice in exercices]


def _donnees_exercice(exercice: Exercice, rendu: UserExercice) -> dict[str, object]:
    jeu = rendu.jeu_de_test
    return {
        "id": exercice.pk,
        "titre": exercice.titre,
        "bareme": exercice.bareme,
        "enonce": nettoyer_enonce(exercice.enonce),
        "enonce_code": exercice.enonce_code,
        "type_exercice": exercice.type_exercice,
        "avec_jeu_de_test": exercice.avec_jeu_de_test,
        "reponse_jeu_de_test_enregistree": rendu.solution_instance_participant,
        "code_enregistre": rendu.code_participant,
        "code_brouillon": rendu.code_brouillon,
        "revision_brouillon": rendu.revision_brouillon,
        "code_a_soumettre": exercice.code_a_soumettre,
        "nb_soumissions_restantes": exercice.nombre_max_soumissions - rendu.nb_soumissions,
        "nb_max_soumissions": exercice.nombre_max_soumissions,
        "retour_en_direct": exercice.retour_en_direct,
        "instance_de_test": jeu.instance if jeu else "",
        "reponse_valide": bool(
            jeu and str(rendu.solution_instance_participant).split() == jeu.reponse.split()
        ),
        "lecture_seule": False,
    }
