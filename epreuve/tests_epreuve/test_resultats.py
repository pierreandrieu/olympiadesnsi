import csv
import json
import re
from datetime import timedelta
from io import BytesIO, StringIO
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from epreuve.models import (
    Epreuve,
    Exercice,
    GroupeParticipeAEpreuve,
    JeuDeTest,
    UserEpreuve,
    UserExercice,
)
from epreuve.services.resultats import exporter_rendus, preparer_rendus_participants
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class ResultatsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        referent = User.objects.create_user(username="organisateur")
        cls.participant = User.objects.create_user(username="equipe_1")
        absent = User.objects.create_user(username="equipe_2")
        cls.debut = timezone.now().replace(microsecond=0)
        cls.epreuve = Epreuve.objects.create(
            nom="Olympiades NSI",
            referent=referent,
            date_debut=cls.debut,
            date_fin=cls.debut + timedelta(hours=1),
        )
        cls.epreuve.ajouter_au_comite(referent)
        cls.referent = referent
        cls.groupe = GroupeParticipant.objects.create(nom="Groupe A", referent=referent)
        groupe_sans_participation = GroupeParticipant.objects.create(
            nom="Groupe B", referent=referent
        )
        for groupe, utilisateur in (
            (cls.groupe, cls.participant),
            (groupe_sans_participation, absent),
        ):
            GroupeParticipeAEpreuve.objects.create(epreuve=cls.epreuve, groupe=groupe)
            ParticipantEstDansGroupe.objects.create(utilisateur=utilisateur, groupe=groupe)

        UserEpreuve.objects.create(
            epreuve=cls.epreuve, participant=cls.participant, debut_epreuve=cls.debut
        )
        UserEpreuve.objects.create(epreuve=cls.epreuve, participant=absent)
        cls.exercice = Exercice.objects.create(
            epreuve=cls.epreuve,
            titre="Comparaison",
            avec_jeu_de_test=True,
        )
        jeu = JeuDeTest.objects.create(exercice=cls.exercice, instance="1 2", reponse=" 1 < 2 ")
        UserExercice.objects.create(
            participant=cls.participant,
            exercice=cls.exercice,
            jeu_de_test=jeu,
            solution_instance_participant="1 < 2\n",
            code_participant="print(1 < 2)\n",
        )
        UserExercice.objects.create(participant=absent, exercice=cls.exercice)
        cls.exercice_libre = Exercice.objects.create(epreuve=cls.epreuve, titre="Question libre")
        UserExercice.objects.create(
            participant=cls.participant,
            exercice=cls.exercice_libre,
            code_participant="réponse libre",
        )

    def test_preparation_rendus_et_statistiques_en_quatre_requetes(self):
        for nombre in (0, 10):
            if nombre:
                exercice_supplementaire = Exercice.objects.bulk_create(
                    [
                        Exercice(epreuve=self.epreuve, titre=f"Exercice {i}", avec_jeu_de_test=True)
                        for i in range(nombre)
                    ]
                )
                UserExercice.objects.bulk_create(
                    [
                        UserExercice(exercice=exercice, participant=self.participant)
                        for exercice in exercice_supplementaire
                    ]
                )
            with self.assertNumQueries(4):
                contexte = preparer_rendus_participants(self.epreuve)
            self.assertEqual(len(contexte["data_for_js"]), 2 + nombre)

        self.assertEqual(contexte["total_inscrits"], 2)
        self.assertEqual(contexte["total_participants"], 1)
        self.assertEqual(contexte["total_groupes_inscrits"], 2)
        self.assertEqual(contexte["total_groupes_avec_participation"], 1)
        actifs = {ligne["username"]: ligne for ligne in contexte["participants"]}
        self.assertEqual(actifs["equipe_1"]["bonnes_reponses"], 1)
        self.assertEqual(actifs["equipe_1"]["groupe_id"], self.groupe.pk)
        self.assertEqual(actifs["equipe_2"]["bonnes_reponses"], 0)

    def test_page_de_rendus_sans_jeu_de_test_attribue(self):
        UserExercice.objects.filter(
            exercice=self.exercice,
            jeu_de_test__isnull=True,
        ).update(solution_instance_participant="Réponse conservée")
        self.client.force_login(self.referent)
        url = reverse("rendus_participants", args=[self.epreuve.hashid])
        reponse = self.client.get(url)
        self.assertContains(reponse, 'id="rendus-participants"')
        self.assertContains(reponse, "jquery.min.js")
        self.assertContains(reponse, "dataTables.min.js")
        self.assertContains(reponse, "data_tables_custom.js")
        bloc = re.search(
            r'<script id="rendus-participants" type="application/json">(.*?)</script>',
            reponse.content.decode(),
        ).group(1)
        self.assertIn(r"\u003C", bloc)
        lignes = {rendu["username"]: rendu for rendu in json.loads(bloc)}
        self.assertEqual(lignes["equipe_1"]["solution"], "1 < 2\n")
        self.assertEqual(lignes["equipe_2"]["expected"], "N/A")
        self.assertEqual(lignes["equipe_2"]["solution"], "Réponse conservée")

    def test_exports_deux_classements_et_resume(self):
        self.client.force_login(self.referent)
        chemins = {
            "exercice": (
                f"Comparaison/equipe_1/reponse_{self.exercice.pk}_equipe_1.txt",
                f"Question libre/equipe_1/code_{self.exercice_libre.pk}_equipe_1.py",
            ),
            "participant": (
                f"equipe_1/Comparaison/reponse_equipe_1_{self.exercice.pk}.txt",
                f"equipe_1/Question libre/code_equipe_1_{self.exercice_libre.pk}.py",
            ),
        }
        for classement, (reponse_attendue, code_attendu) in chemins.items():
            with self.subTest(classement=classement):
                with self.assertNumQueries(2):
                    exporter_rendus(self.epreuve, classement)
                url = reverse("export_data", args=[self.epreuve.hashid, classement])
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 200)
                self.assertEqual(reponse["Content-Type"], "application/zip")
                with ZipFile(BytesIO(reponse.content)) as archive:
                    self.assertEqual(len(archive.namelist()), 6)
                    self.assertEqual(
                        archive.read(reponse_attendue).decode(),
                        "##### reponse_equipe :\n1 < 2\n\n"
                        "##### reponse_attendue :\n1 < 2\n\n"
                        "##### jeu_de_test :\n1 2",
                    )
                    self.assertEqual(archive.read(code_attendu).decode(), "réponse libre")
                    resume = archive.read("resume_epreuve.tsv").decode()
                    entete, *lignes = csv.reader(StringIO(resume), delimiter="\t")
                    self.assertEqual(
                        entete, ["username", "date/heure de debut", "nombre de bonnes reponses"]
                    )
                    self.assertCountEqual(
                        lignes,
                        [
                            ["equipe_1", self.debut.strftime("%Y-%m-%d %H:%M:%S"), "1"],
                            ["equipe_2", "N/A", "0"],
                        ],
                    )
