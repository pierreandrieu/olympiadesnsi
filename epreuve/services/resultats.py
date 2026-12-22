"""Prépare le bilan de participation et les archives des rendus."""

import csv
import zipfile
from collections import Counter
from io import BytesIO, StringIO

from django.db.models import Count, Exists, Max, OuterRef, Q

from epreuve.models import Epreuve, UserEpreuve, UserExercice
from epreuve.utils import est_valide_reponse_jeu_de_test


def preparer_rendus_participants(epreuve: Epreuve) -> dict:
    rendus = UserExercice.objects.filter(
        exercice__epreuve=epreuve,
        exercice__avec_jeu_de_test=True,
    ).values(
        "exercice_id",
        "exercice__titre",
        "participant_id",
        "participant__username",
        "solution_instance_participant",
        "jeu_de_test__reponse",
    )
    bonnes_reponses = Counter()
    details = []
    for rendu in rendus:
        solution = rendu["solution_instance_participant"]
        attendu = rendu["jeu_de_test__reponse"]
        participant_id = rendu["participant_id"]
        if solution and attendu is not None and est_valide_reponse_jeu_de_test(solution, attendu):
            bonnes_reponses[participant_id] += 1
        details.append(
            {
                "exerciceId": rendu["exercice_id"],
                "exerciceTitre": rendu["exercice__titre"],
                "participantId": participant_id,
                "username": rendu["participant__username"],
                "solution": solution or "N/A",
                "expected": attendu if attendu is not None else "N/A",
            }
        )

    participations = (
        UserEpreuve.objects.filter(epreuve=epreuve)
        .values("participant_id", "participant__username", "debut_epreuve")
        .annotate(groupe_id=Max("participant__appartenances__groupe_id"))
        .order_by("participant_id")
    )
    participants = [
        {
            "id": ligne["participant_id"],
            "username": ligne["participant__username"],
            "debut_epreuve": ligne["debut_epreuve"],
            "groupe_id": ligne["groupe_id"],
            "bonnes_reponses": bonnes_reponses[ligne["participant_id"]],
        }
        for ligne in participations
    ]

    ouvertures_dans_groupe = UserEpreuve.objects.filter(
        epreuve=epreuve,
        debut_epreuve__isnull=False,
        participant__appartenances__groupe_id=OuterRef("pk"),
    )
    statistiques_groupes = epreuve.groupes_participants.annotate(
        a_participe=Exists(ouvertures_dans_groupe),
    ).aggregate(
        total_groupes_inscrits=Count("pk"),
        total_groupes_avec_participation=Count("pk", filter=Q(a_participe=True)),
    )

    return {
        "epreuve": epreuve,
        "exercices": list(epreuve.exercices.values("id", "titre")),
        "participants": participants,
        "total_inscrits": len(participants),
        "total_participants": sum(ligne["debut_epreuve"] is not None for ligne in participants),
        "data_for_js": details,
        **statistiques_groupes,
    }


def exporter_rendus(epreuve: Epreuve, classement: str) -> BytesIO:
    ordres = {
        "exercice": ("exercice_id", "participant_id"),
        "participant": ("participant_id", "exercice_id"),
    }
    rendus = list(
        UserExercice.objects.filter(exercice__epreuve=epreuve)
        .select_related("exercice", "participant", "jeu_de_test")
        .order_by(*ordres.get(classement, ("pk",)))
    )
    bonnes_reponses = Counter()
    for rendu in rendus:
        if (
            rendu.jeu_de_test is not None
            and rendu.solution_instance_participant
            and est_valide_reponse_jeu_de_test(
                rendu.solution_instance_participant,
                rendu.jeu_de_test.reponse,
            )
        ):
            bonnes_reponses[rendu.participant_id] += 1

    resume = StringIO()
    ecrivain = csv.writer(resume, delimiter="\t")
    ecrivain.writerow(["username", "date/heure de debut", "nombre de bonnes reponses"])
    participations = UserEpreuve.objects.filter(epreuve=epreuve).values_list(
        "participant_id",
        "participant__username",
        "debut_epreuve",
    )
    for participant_id, username, debut in participations:
        horodatage = debut.strftime("%Y-%m-%d %H:%M:%S") if debut else "N/A"
        ecrivain.writerow([username, horodatage, bonnes_reponses[participant_id]])

    tampon = BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("resume_epreuve.tsv", resume.getvalue())
        if classement in ordres:
            for rendu in rendus:
                _ajouter_rendu_a_archive(archive, rendu, classement)
    tampon.seek(0)
    return tampon


def _ajouter_rendu_a_archive(
    archive: zipfile.ZipFile, rendu: UserExercice, classement: str
) -> None:
    exercice = rendu.exercice
    username = rendu.participant.username
    if classement == "exercice":
        dossier = f"{exercice.titre}/{username}"
        suffixe = f"{exercice.pk}_{username}"
    else:
        dossier = f"{username}/{exercice.titre}"
        suffixe = f"{username}_{exercice.pk}"

    if exercice.avec_jeu_de_test:
        jeu = rendu.jeu_de_test
        solution = (rendu.solution_instance_participant or "").strip()
        attendu = (jeu.reponse or "").strip() if jeu else ""
        instance = jeu.instance if jeu else "N/A"
        archive.writestr(
            f"{dossier}/reponse_{suffixe}.txt",
            f"##### reponse_equipe :\n{solution}\n\n"
            f"##### reponse_attendue :\n{attendu}\n\n"
            f"##### jeu_de_test :\n{instance}",
        )
    archive.writestr(f"{dossier}/code_{suffixe}.py", rendu.code_participant or "")
