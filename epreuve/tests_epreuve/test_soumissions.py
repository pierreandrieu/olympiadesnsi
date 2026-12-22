from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth.models import Group, User
from django.db import close_old_connections, connection, connections
from django.test import TestCase, TransactionTestCase, override_settings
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
from epreuve.services.soumissions import LimiteSoumissionsAtteinte, enregistrer_soumission
from olympiadesnsi.constants import MAX_REPONSE_LENGTH
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


def creer_situation_soumission():
    referent = User.objects.create_user(username="organisateur")
    equipe = User.objects.create_user(username="equipe")
    role, _ = Group.objects.get_or_create(name="Participant")
    equipe.groups.add(role)
    maintenant = timezone.now()
    epreuve = Epreuve.objects.create(
        nom="Épreuve",
        referent=referent,
        date_debut=maintenant - timedelta(hours=1),
        date_fin=maintenant + timedelta(hours=1),
    )
    groupe = GroupeParticipant.objects.create(nom="Groupe A", referent=referent)
    GroupeParticipeAEpreuve.objects.create(epreuve=epreuve, groupe=groupe)
    ParticipantEstDansGroupe.objects.create(utilisateur=equipe, groupe=groupe)
    exercice = Exercice.objects.create(
        epreuve=epreuve,
        titre="Exercice",
        avec_jeu_de_test=True,
        nombre_max_soumissions=1,
    )
    jeu = JeuDeTest.objects.create(exercice=exercice, instance="quarante-deux", reponse="42")
    rendu = UserExercice.objects.create(participant=equipe, exercice=exercice, jeu_de_test=jeu)
    return epreuve, equipe, rendu


@override_settings(RATELIMIT_ENABLE=False)
class SoumissionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.epreuve, cls.equipe, cls.rendu = creer_situation_soumission()

    def setUp(self):
        self.client.force_login(self.equipe)
        self.url = reverse("soumettre", args=[self.epreuve.hashid])

    def soumettre(self, **champs):
        return self.client.post(
            self.url,
            {"exercice_id": self.rendu.exercice_id, "solution_instance": "42", **champs},
            content_type="application/json",
        )

    def test_derniere_tentative_normalisee_puis_refusee(self):
        reponse = self.soumettre(code_soumis="\tprint(42)\u200b\u00a0")
        self.assertEqual(
            reponse.json(),
            {
                "success": True,
                "reponse_valide": True,
                "nb_soumissions_restantes": 0,
                "code_enregistre": "    print(42) ",
                "reponse_jeu_de_test_enregistree": "42",
                "code_requis": True,
            },
        )
        reponse = self.soumettre(solution_instance="43")
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()["error"], "Nombre maximum de soumissions atteint")
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.nb_soumissions, 1)
        self.assertEqual(self.rendu.solution_instance_participant, "42")

    def test_exercice_sans_jeu_de_test(self):
        Exercice.objects.filter(pk=self.rendu.exercice_id).update(avec_jeu_de_test=False)
        self.assertEqual(
            self.soumettre().json(),
            {
                "success": True,
                "nb_soumissions_restantes": 0,
                "code_enregistre": "",
                "reponse_jeu_de_test_enregistree": "42",
            },
        )

    def test_jeu_de_test_non_attribue(self):
        UserExercice.objects.filter(pk=self.rendu.pk).update(jeu_de_test=None)
        resultat = self.soumettre().json()
        self.assertTrue(resultat["success"])
        self.assertFalse(resultat["reponse_valide"])

    def test_chronometre_ecoule_sans_tentative_consommee(self):
        Epreuve.objects.filter(pk=self.epreuve.pk).update(temps_limite=True, duree=30)
        UserEpreuve.objects.create(
            epreuve=self.epreuve,
            participant=self.equipe,
            debut_epreuve=timezone.now() - timedelta(minutes=31),
        )
        self.assertRedirects(
            self.soumettre(),
            reverse("afficher_epreuve", args=[self.epreuve.hashid]),
            fetch_redirect_response=False,
        )
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.nb_soumissions, 0)

    def test_entrees_invalides_et_reponse_trop_longue(self):
        for donnees in (
            [],
            {"exercice_id": None},
            {"exercice_id": True},
            {"exercice_id": 1.5},
            {"exercice_id": self.rendu.exercice_id, "code_soumis": []},
        ):
            with self.subTest(donnees=donnees):
                reponse = self.client.post(self.url, donnees, content_type="application/json")
                self.assertEqual(reponse.status_code, 400)
        self.assertEqual(
            self.soumettre(solution_instance="a" * (MAX_REPONSE_LENGTH + 1)).status_code, 413
        )
        self.rendu.refresh_from_db()
        self.assertEqual(self.rendu.nb_soumissions, 0)

    def test_un_rendu_provenant_d_une_autre_epreuve_est_ignore(self):
        autre_epreuve = Epreuve.objects.create(
            nom="Autre épreuve",
            referent=self.epreuve.referent,
            date_debut=self.epreuve.date_debut,
            date_fin=self.epreuve.date_fin,
        )
        autre_exercice = Exercice.objects.create(epreuve=autre_epreuve, titre="Autre exercice")
        autre_rendu = UserExercice.objects.create(participant=self.equipe, exercice=autre_exercice)
        self.assertEqual(self.soumettre(exercice_id=autre_exercice.pk).status_code, 404)
        autre_rendu.refresh_from_db()
        self.assertEqual(autre_rendu.nb_soumissions, 0)


@skipUnless(connection.vendor == "postgresql", "Ce test utilise les verrous de ligne PostgreSQL.")
class SoumissionsSimultaneesTests(TransactionTestCase):
    def test_une_seule_ecriture_pour_la_derniere_tentative(self):
        epreuve, equipe, rendu = creer_situation_soumission()
        exercice_id = rendu.exercice_id
        rendez_vous = Barrier(2, timeout=5)

        def tenter(solution):
            close_old_connections()
            try:
                rendez_vous.wait()
                enregistrer_soumission(epreuve, equipe, exercice_id, "", solution)
            except LimiteSoumissionsAtteinte:
                return None
            else:
                return solution
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as execution:
            resultats = list(execution.map(tenter, ["42", "43"], timeout=10))

        reussites = [solution for solution in resultats if solution is not None]
        self.assertEqual(len(reussites), 1)
        rendu.refresh_from_db()
        self.assertEqual(rendu.nb_soumissions, 1)
        self.assertEqual(rendu.solution_instance_participant, reussites[0])
