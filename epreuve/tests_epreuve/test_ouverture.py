from datetime import timedelta

from django.contrib.auth.models import Group, User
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
from epreuve.services.ouverture import preparer_exercices_participant, temps_restant_a_ouverture
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class OuvertureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        referent = User.objects.create_user(username="organisateur")
        cls.participant = User.objects.create_user(username="equipe")
        role, _ = Group.objects.get_or_create(name="Participant")
        cls.participant.groups.add(role)
        maintenant = timezone.now()
        cls.epreuve = Epreuve.objects.create(
            nom="Épreuve",
            referent=referent,
            date_debut=maintenant - timedelta(hours=1),
            date_fin=maintenant + timedelta(hours=1),
        )
        groupe = GroupeParticipant.objects.create(nom="Groupe A", referent=referent)
        GroupeParticipeAEpreuve.objects.create(epreuve=cls.epreuve, groupe=groupe)
        ParticipantEstDansGroupe.objects.create(utilisateur=cls.participant, groupe=groupe)

    def ajouter_exercices(self, nombre, debut=1):
        exercices = Exercice.objects.bulk_create(
            [
                Exercice(
                    epreuve=self.epreuve, titre=f"Exercice {i}", numero=i, avec_jeu_de_test=True
                )
                for i in range(debut, debut + nombre)
            ]
        )
        JeuDeTest.objects.bulk_create(
            [
                JeuDeTest(exercice=exercice, instance=str(exercice.numero), reponse="42")
                for exercice in exercices
            ]
        )
        return exercices

    def test_creation_et_attribution_en_lot_puis_reprise(self):
        exercices = []
        for nombre in (5, 30):
            with self.subTest(nombre=nombre):
                exercices.extend(
                    self.ajouter_exercices(nombre - len(exercices), debut=len(exercices) + 1)
                )
                UserExercice.objects.filter(participant=self.participant).delete()
                with self.assertNumQueries(6):
                    donnees = preparer_exercices_participant(self.epreuve, self.participant)
                self.assertEqual(len(donnees), nombre)
                self.assertEqual(
                    [ligne["instance_de_test"] for ligne in donnees],
                    list(map(str, range(1, nombre + 1))),
                )

                UserExercice.objects.filter(
                    exercice=exercices[0], participant=self.participant
                ).update(
                    code_participant="print(42)",
                    solution_instance_participant="42",
                    nb_soumissions=3,
                )
                with self.assertNumQueries(2):
                    reprise = preparer_exercices_participant(self.epreuve, self.participant)
                self.assertEqual(reprise[0]["code_enregistre"], "print(42)")
                self.assertTrue(reprise[0]["reponse_valide"])
                self.assertEqual(reprise[0]["nb_soumissions_restantes"], 47)
                self.assertEqual(reprise[0]["instance_de_test"], donnees[0]["instance_de_test"])

    def test_mode_sequentiel_et_jeu_encore_indisponible(self):
        self.epreuve.exercices_un_par_un = True
        self.assertEqual(preparer_exercices_participant(self.epreuve, self.participant), [])
        premier, dernier = self.ajouter_exercices(2)
        dernier.jeux_de_test.all().delete()
        donnees = preparer_exercices_participant(self.epreuve, self.participant)
        self.assertEqual(
            [(ligne["id"], ligne["instance_de_test"]) for ligne in donnees], [(dernier.pk, "")]
        )
        self.assertEqual(UserExercice.objects.filter(participant=self.participant).count(), 2)

        UserExercice.objects.filter(exercice=dernier, participant=self.participant).update(
            solution_instance_participant="42",
            code_participant="print(42)",
        )
        donnees = preparer_exercices_participant(self.epreuve, self.participant)
        self.assertEqual([ligne["id"] for ligne in donnees], [premier.pk])
        UserExercice.objects.filter(exercice=premier, participant=self.participant).update(
            solution_instance_participant="42",
            code_participant="print(42)",
        )
        donnees = preparer_exercices_participant(self.epreuve, self.participant)
        self.assertEqual([ligne["id"] for ligne in donnees], [dernier.pk])

    def test_chronometre_demarre_une_fois_et_le_delai_ecoule_bloque_la_page(self):
        self.epreuve.temps_limite = True
        self.epreuve.duree = 30
        self.epreuve.save(update_fields=["temps_limite", "duree"])
        self.assertGreater(temps_restant_a_ouverture(self.epreuve, self.participant), 0)
        participation = UserEpreuve.objects.get(epreuve=self.epreuve, participant=self.participant)
        debut = participation.debut_epreuve

        with self.assertNumQueries(1):
            temps_restant_a_ouverture(self.epreuve, self.participant)
        participation.refresh_from_db()
        self.assertEqual(participation.debut_epreuve, debut)

        participation.debut_epreuve = timezone.now() - timedelta(minutes=31)
        participation.save(update_fields=["debut_epreuve"])
        self.ajouter_exercices(1)
        self.client.force_login(self.participant)
        reponse = self.client.get(reverse("afficher_epreuve", args=[self.epreuve.hashid]))
        self.assertTemplateUsed(reponse, "epreuve/erreurs/temps_ecoule.html")
        self.assertFalse(UserExercice.objects.filter(participant=self.participant).exists())
