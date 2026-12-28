from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, Exercice, UserEpreuve


class TableauJuryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.jure = User.objects.create_user(username="jure")
        cls.jure.groups.add(Group.objects.get_or_create(name="Organisateur")[0])
        cls.autre = User.objects.create_user(username="autre")
        maintenant = timezone.now()

        def creer_epreuve(nom, referent):
            return Epreuve.objects.create(
                nom=nom, referent=referent,
                date_debut=maintenant - timedelta(days=1),
                date_fin=maintenant + timedelta(days=1),
                temps_limite=True, duree=100,
            )

        cls.epreuve = creer_epreuve("Concours test", cls.jure)
        cls.epreuve.ajouter_au_comite(cls.jure)
        cls.vide = creer_epreuve("Sujet vide", cls.jure)
        cls.vide.ajouter_au_comite(cls.jure)
        cls.masquee = creer_epreuve("Epreuve confidentielle", cls.autre)
        cls.masquee.ajouter_au_comite(cls.autre)

        for numero in (1, 2):
            Exercice.objects.create(epreuve=cls.epreuve, titre=f"Exercice {numero}", numero=numero)
        for numero in (1, 2, 3):
            equipe = User.objects.create_user(username=f"equipe-{numero}")
            UserEpreuve.objects.create(
                participant=equipe, epreuve=cls.epreuve,
                debut_epreuve=maintenant if numero == 1 else None,
            )
            # Un démarrage de la même équipe à une autre épreuve ne compte pas.
            UserEpreuve.objects.create(
                participant=equipe, epreuve=cls.masquee, debut_epreuve=maintenant,
            )

    def test_compteurs_independants_et_une_seule_requete(self):
        with self.assertNumQueries(1):
            epreuves = {e.pk: e for e in Epreuve.pour_liste_organisateur(self.jure)}
            self.assertEqual(set(epreuves), {self.epreuve.pk, self.vide.pk})
            epreuve = epreuves[self.epreuve.pk]
            self.assertEqual(epreuve.nombre_exercices, 2)
            self.assertEqual(epreuve.nombre_equipes_inscrites, 3)
            self.assertEqual(epreuve.nombre_equipes_demarre, 1)
            self.assertFalse(epreuve.est_close())
            self.assertFalse(epreuve.pas_commencee())
            self.assertEqual(epreuve.duree, 100)
            self.assertEqual(epreuve.referent.username, "jure")
            self.assertFalse(epreuve.inscription_externe)
            vide = epreuves[self.vide.pk]
            self.assertEqual(vide.nombre_exercices, 0)
            self.assertEqual(vide.nombre_equipes_inscrites, 0)
            self.assertEqual(vide.nombre_equipes_demarre, 0)

    def test_page_jury_et_visibilite(self):
        self.client.force_login(self.jure)
        with self.settings(OLYMPIADES_EPREUVE_ID=self.epreuve.pk):
            reponse = self.client.get(reverse("espace_organisateur"))
        self.assertContains(reponse, "Concours test")
        self.assertContains(reponse, "Session de référence")
        self.assertContains(reponse, "Équipes ayant démarré")
        self.assertContains(reponse, reverse("rendus_participants", args=[self.epreuve.hashid]))
        self.assertNotContains(reponse, "Epreuve confidentielle")

    def test_non_organisateur_refuse(self):
        self.client.force_login(self.autre)
        self.assertEqual(self.client.get(reverse("espace_organisateur")).status_code, 403)
