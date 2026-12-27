from datetime import timedelta

from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, JeuDeTest, UserEpreuve, UserExercice
from epreuve.services.ouverture import temps_restant_a_ouverture
from inscription.models import (
    Etablissement, InscripteurExterne, InscriptionExterne, InscriptionAnnales,
    InscriptionOlympiades, InscriptionOlympiadesGroupe,
)
from login.activation import code_activation_equipe
from login.models import PremiereConnexionEquipe
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class SuiviEnseignantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        instant = timezone.now()
        referent = User.objects.create_user(username="referent")
        cls.epreuve = Epreuve.objects.create(
            nom="Concours", referent=referent, date_debut=instant - timedelta(minutes=5),
            date_fin=instant + timedelta(hours=2), temps_limite=True, duree=100,
        )
        cls.etablissement = Etablissement.objects.create(code_uai="0911577V", nom="Lycée")
        role, _ = Group.objects.get_or_create(name="Participant")
        for indice in (1, 2):
            professeur = InscripteurExterne.objects.create(email=f"prof{indice}@example.org")
            lien = InscriptionExterne.objects.create(
                epreuve=cls.epreuve, inscripteur=professeur, token=f"token-{indice}",
            )
            inscription = InscriptionOlympiades.objects.create(
                epreuve=cls.epreuve, etablissement=cls.etablissement,
                code_uai=cls.etablissement.code_uai, email_enseignant=professeur.email,
            )
            groupe = GroupeParticipant.objects.create(nom=f"Groupe {indice}", referent=referent)
            InscriptionOlympiadesGroupe.objects.create(
                inscription=inscription, groupe=groupe,
                type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
            )
            equipe = User.objects.create_user(username=f"equipe-{indice}")
            equipe.groups.add(role)
            ParticipantEstDansGroupe.objects.create(groupe=groupe, utilisateur=equipe)
            if indice == 1:
                cls.lien, cls.equipe, cls.groupe = lien, equipe, groupe
            else:
                cls.autre_equipe = equipe
        cls.debut = instant
        cls.participation = UserEpreuve.objects.create(
            epreuve=cls.epreuve, participant=cls.equipe, debut_epreuve=instant,
        )
        exercice = Exercice.objects.create(epreuve=cls.epreuve, titre="Calcul", avec_jeu_de_test=True, retour_en_direct=True)
        jeu = JeuDeTest.objects.create(exercice=exercice, instance="7", reponse="42")
        cls.rendu = UserExercice.objects.create(
            participant=cls.equipe, exercice=exercice, jeu_de_test=jeu,
            nb_soumissions=2, solution_instance_participant="42", code_participant="print(42)",
        )

    def tableau(self):
        return self.client.get(reverse("olympiades_mots_de_passe", args=[self.lien.token]))

    def reset(self, equipe):
        return reverse("olympiades_reset_mot_de_passe", args=[self.lien.token, equipe.pk])

    def test_suivi_limite_aux_equipes_du_professeur_et_indicateur_direct(self):
        reponse = self.tableau()
        self.assertContains(reponse, self.equipe.username)
        self.assertNotContains(reponse, self.autre_equipe.username)
        bloc = reponse.context["pratique"]
        (ligne,) = bloc["lignes"]
        self.assertEqual(ligne["traites"], 1)
        self.assertEqual(ligne["tests_passes"], 1)
        self.assertEqual(bloc["nb_tests_visibles"], 1)
        self.assertEqual(ligne["fin"], self.debut + timedelta(minutes=100))
        self.assertContains(reponse, "Jeux de test passés")
        self.assertNotContains(reponse, "print(42)")
        self.assertIn("no-store", reponse["Cache-Control"])

    def test_jeu_sans_indicateur_non_compte_meme_apres_cloture(self):
        exercice = Exercice.objects.create(epreuve=self.epreuve, titre="Secret",
                                          avec_jeu_de_test=True, retour_en_direct=False)
        jeu = JeuDeTest.objects.create(exercice=exercice, instance="2", reponse="3")
        UserExercice.objects.create(participant=self.equipe, exercice=exercice, jeu_de_test=jeu,
                                   nb_soumissions=1, solution_instance_participant="3")
        for date_fin in (self.epreuve.date_fin, timezone.now() - timedelta(seconds=1)):
            Epreuve.objects.filter(pk=self.epreuve.pk).update(date_fin=date_fin)
            bloc = self.tableau().context["pratique"]
            (ligne,) = bloc["lignes"]
            self.assertEqual(ligne["traites"], 2)
            self.assertEqual(ligne["tests_passes"], 1)
            self.assertEqual(bloc["nb_tests_visibles"], 1)

    def test_derniere_soumission_et_non_nombre_de_tentatives(self):
        UserExercice.objects.filter(pk=self.rendu.pk).update(
            solution_instance_participant="faux", nb_soumissions=3,
        )
        (ligne,) = self.tableau().context["pratique"]["lignes"]
        self.assertEqual(ligne["tests_passes"], 0)

    def test_formulaire_reset_csrf_origine_same_origin(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get(reverse("olympiades_mots_de_passe", args=[self.lien.token]))
        self.assertEqual(page["Referrer-Policy"], "same-origin")
        donnees = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        # Le jeton seul ne permet pas de contourner le contrôle d'origine.
        self.assertEqual(client.post(self.reset(self.equipe), donnees, HTTP_ORIGIN="null").status_code, 403)
        self.assertEqual(client.post(self.reset(self.equipe), donnees, HTTP_ORIGIN="http://testserver").status_code, 302)

    def test_reset_interdit_pour_autre_professeur_et_requete_get(self):
        ancien = self.autre_equipe.password
        self.assertEqual(self.client.post(self.reset(self.autre_equipe)).status_code, 404)
        self.assertEqual(self.client.get(self.reset(self.equipe)).status_code, 405)
        self.autre_equipe.refresh_from_db()
        self.assertEqual(ancien, self.autre_equipe.password)

    def test_reset_protege_par_csrf_et_exclut_les_comptes_privilegies(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.reset(self.equipe)).status_code, 403)
        User.objects.filter(pk=self.equipe.pk).update(is_staff=True)
        self.assertEqual(self.client.post(self.reset(self.equipe)).status_code, 404)
        self.assertNotContains(self.tableau(), self.equipe.username)

    def test_annales_limitees_aux_groupes_du_professeur(self):
        annale = Epreuve.objects.create(
            nom="Annale", referent=self.epreuve.referent,
            date_debut=self.epreuve.date_debut, date_fin=self.epreuve.date_fin,
        )
        self.epreuve.annale = annale
        self.epreuve.save(update_fields=["annale"])
        inscription = InscriptionAnnales.objects.create(
            epreuve=self.epreuve, email_enseignant=self.lien.inscripteur.email,
        )
        inscription.groupes_associes.add(self.groupe)
        annale.inscrire_groupe(self.groupe)
        exercice = Exercice.objects.create(epreuve=annale, titre="Test annale",
                                          avec_jeu_de_test=True, retour_en_direct=True)
        jeu = JeuDeTest.objects.create(exercice=exercice, instance="1", reponse="2")
        UserExercice.objects.update_or_create(participant=self.equipe, exercice=exercice,
            defaults={"jeu_de_test": jeu, "nb_soumissions": 1, "solution_instance_participant": "2"})
        reponse = self.tableau()
        (bloc,) = reponse.context["annales_suivi"]
        self.assertEqual([ligne["id"] for ligne in bloc["lignes"]], [self.equipe.pk])
        self.assertEqual(bloc["lignes"][0]["tests_passes"], 1)
        self.assertNotContains(reponse, "Après clôture")

    def test_reset_preserve_rendus_et_chronometre(self):
        ancien_code = code_activation_equipe(self.equipe)
        self.assertEqual(self.client.post(self.reset(self.equipe)).status_code, 302)
        self.equipe.refresh_from_db()
        self.assertNotEqual(ancien_code, code_activation_equipe(self.equipe))
        self.assertContains(self.tableau(), code_activation_equipe(self.equipe))
        self.participation.refresh_from_db()
        self.rendu.refresh_from_db()
        self.assertEqual(self.participation.debut_epreuve, self.debut)
        self.assertEqual(self.rendu.nb_soumissions, 2)

    def test_lien_expire(self):
        InscriptionExterne.objects.filter(pk=self.lien.pk).update(
            date_creation=timezone.now() - timedelta(days=2),
        )
        self.assertTemplateUsed(self.tableau(), "inscription/erreur_lien_expire.html")
        ancien = self.equipe.password
        self.client.post(self.reset(self.equipe))
        self.equipe.refresh_from_db()
        self.assertEqual(ancien, self.equipe.password)

    def test_premiere_connexion_memorisee_une_seule_fois(self):
        client = Client()
        client.force_login(self.equipe)
        premiere = PremiereConnexionEquipe.objects.get(equipe=self.equipe).date
        client.logout()
        client.force_login(self.equipe)
        self.assertEqual(PremiereConnexionEquipe.objects.get(equipe=self.equipe).date, premiere)

    def test_debut_epreuve_sans_chronometre(self):
        sujet = Epreuve.objects.create(
            nom="Entraînement", referent=self.epreuve.referent,
            date_debut=self.epreuve.date_debut, date_fin=self.epreuve.date_fin,
        )
        self.assertIsNone(temps_restant_a_ouverture(sujet, self.equipe))
        debut = UserEpreuve.objects.get(epreuve=sujet, participant=self.equipe).debut_epreuve
        self.assertIsNotNone(debut)
        temps_restant_a_ouverture(sujet, self.equipe)
        self.assertEqual(UserEpreuve.objects.get(epreuve=sujet, participant=self.equipe).debut_epreuve, debut)

    def test_admin_reserve_aux_superutilisateurs(self):
        self.assertTrue(admin.site.is_registered(Epreuve))
        self.assertTrue(admin.site.is_registered(GroupeParticipant))
        self.assertTrue(admin.site.is_registered(InscriptionOlympiades))
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        url = reverse("admin:epreuve_epreuve_changelist")
        self.assertEqual(self.client.get(url).status_code, 403)
        superuser = User.objects.create_superuser(username="admin", password="mot-de-passe-test")
        self.client.force_login(superuser)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:epreuve_epreuve_add")).status_code, 403)
        self.assertNotContains(self.client.get(reverse(
            "admin:inscription_inscriptionexterne_change", args=[self.lien.pk]
        )), self.lien.token)
