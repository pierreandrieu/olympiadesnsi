import csv
from collections import defaultdict

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from epreuve.models import Epreuve, UserExercice
from epreuve.utils import est_valide_reponse_jeu_de_test
from inscription.models import InscriptionOlympiadesGroupe
from participants.models import ParticipantEstDansGroupe


class Command(BaseCommand):
    help = "Export des données des participants de l'épreuve olympiades"

    def handle(self, *args, **options):

        epreuve = Epreuve.objects.get(
            id=settings.OLYMPIADES_EPREUVE_ID
        )

        self.stdout.write(
            f"Export des données pour : {epreuve.nom}"
        )

        # --------------------------------------------------
        # Calcul des bonnes réponses
        # --------------------------------------------------

        bonnes_reponses_par_participant = defaultdict(int)

        user_exercices = (
            UserExercice.objects
            .filter(
                exercice__epreuve=epreuve,
                exercice__avec_jeu_de_test=True
            )
            .select_related(
                "participant",
                "jeu_de_test",
                "exercice"
            )
        )

        for ue in user_exercices:

            if not ue.solution_instance_participant:
                continue

            if est_valide_reponse_jeu_de_test(
                ue.solution_instance_participant,
                ue.jeu_de_test.reponse
            ):
                bonnes_reponses_par_participant[ue.participant_id] += 1

        # --------------------------------------------------
        # Participants inscrits
        # --------------------------------------------------

        participants = list(
            User.objects
            .filter(
                user_epreuves__epreuve=epreuve
            )
            .distinct()
        )

        participants.sort(
            key=lambda participant: (
                -bonnes_reponses_par_participant.get(
                    participant.id,
                    0
                ),
                participant.username
            )
        )

        nom_fichier = (
            f"donnees_epreuve_{epreuve.id}.csv"
        )

        with open(
            nom_fichier,
            "w",
            newline="",
            encoding="utf-8"
        ) as fichier:

            writer = csv.writer(
                fichier,
                delimiter=";"
            )

            writer.writerow([
                "username",
                "bonnes_reponses",
                "nom_prof",
                "etablissement",
                "email_prof",
                "code_uai",
            ])

            for participant in participants:

                nom_prof = ""
                email_prof = ""
                nom_etablissement = ""
                code_uai = ""

                appartenance = (
                    ParticipantEstDansGroupe.objects
                    .select_related("groupe")
                    .filter(
                        utilisateur=participant,
                        groupe__epreuves=epreuve
                    )
                    .first()
                )

                if appartenance:

                    lien_inscription = (
                        InscriptionOlympiadesGroupe.objects
                        .select_related(
                            "inscription",
                            "inscription__etablissement"
                        )
                        .filter(
                            groupe=appartenance.groupe
                        )
                        .first()
                    )

                    if lien_inscription:

                        inscription = (
                            lien_inscription.inscription
                        )

                        nom_prof = (
                            inscription.nom_enseignant
                        )

                        email_prof = (
                            inscription.email_enseignant
                        )

                        if inscription.etablissement:

                            nom_etablissement = (
                                inscription.etablissement.nom
                            )

                            code_uai = (
                                inscription.etablissement.code_uai
                            )

                writer.writerow([
                    participant.username,
                    bonnes_reponses_par_participant.get(
                        participant.id,
                        0
                    ),
                    nom_prof,
                    nom_etablissement,
                    email_prof,
                    code_uai,
                ])

        self.stdout.write(
            self.style.SUCCESS(
                f"CSV généré : {nom_fichier}"
            )
        )