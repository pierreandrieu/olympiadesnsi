from datetime import timedelta
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.db import IntegrityError, connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, UserEpreuve
from inscription.models import (
    AnonymatEpreuveEcrite,
    CompteurParticipantsAssocies,
    Etablissement,
    InscripteurExterne,
    InscriptionExterne,
    InscriptionOlympiades,
)
from participants.models import GroupeParticipant


@skipUnless(connection.vendor == "postgresql", "Le service utilise les verrous PostgreSQL.")
@override_settings(OLYMPIADES_DATE_LIMITE_INSCRIPTION=None)
class EnregistrementOlympiadesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Group.objects.get_or_create(name="Participant")
        cls.referent = User.objects.create_user(username="organisateur")
        debut = timezone.now() + timedelta(days=1)
        cls.epreuve = Epreuve.objects.create(
            nom="Olympiades NSI",
            referent=cls.referent,
            date_debut=debut,
            date_fin=debut + timedelta(days=1),
        )
        enseignant = InscripteurExterne.objects.create(email="prof@example.org")
        cls.lien = InscriptionExterne.objects.create(
            epreuve=cls.epreuve,
            inscripteur=enseignant,
            token="lien-pour-les-tests",
        )

    def creer(self, equipes=0, **champs):
        url = reverse("olympiades_nouvelle_inscription", args=[self.lien.token])
        return self.client.post(
            url,
            {
                "code_uai": "0911577V",
                "nom_etablissement": "Lycée",
                "commune": "Ville",
                "email_etablissement": "lycee@example.org",
                "nom_enseignant": "Enseignant",
                "nb_candidats_ecrit": 2,
                "nb_equipes_pratique": equipes,
                **champs,
            },
        )

    def modifier(self, inscription, nb_candidats, equipes):
        url = reverse("olympiades_editer_inscription", args=[self.lien.token, inscription.pk])
        return self.client.post(
            url,
            {
                "nb_candidats_ecrit": nb_candidats,
                "nb_equipes_a_ajouter": equipes,
            },
        )

    def anonymats(self, inscription):
        return list(
            inscription.anonymats_ecrits.filter(actif=True)
            .order_by("numero")
            .values_list("numero", flat=True)
        )

    def test_creation_ecrit_seul(self):
        reponse = self.creer()
        self.assertRedirects(
            reponse,
            reverse("olympiades_portail", args=[self.lien.token]),
            fetch_redirect_response=False,
        )
        inscription = InscriptionOlympiades.objects.get()
        self.assertEqual(self.anonymats(inscription), [1, 2])
        self.assertFalse(inscription.groupes_associes.exists())

    def test_creation_mixte_et_ajout_equipes(self):
        self.assertEqual(self.creer(equipes=2).status_code, 302)
        inscription = InscriptionOlympiades.objects.get()
        self.assertEqual(self.modifier(inscription, nb_candidats=3, equipes=1).status_code, 302)
        inscription.refresh_from_db()
        self.assertEqual(self.anonymats(inscription), [1, 2, 3])
        self.assertEqual(inscription.nb_equipes_pratique, 3)
        liens = list(inscription.groupes_associes.order_by("numero"))
        self.assertEqual([lien.numero for lien in liens], [1, 2])
        self.assertEqual([lien.groupe.participants().count() for lien in liens], [2, 1])
        self.assertEqual(UserEpreuve.objects.filter(epreuve=self.epreuve).count(), 3)

    def test_le_doublon_conserve_les_coordonnees_et_les_effectifs(self):
        self.assertEqual(self.creer().status_code, 302)
        reponse = self.creer(equipes=1, nom_etablissement="Autre nom")
        self.assertContains(reponse, "Établissement déjà inscrit")
        inscription = InscriptionOlympiades.objects.get()
        self.assertEqual(inscription.etablissement.nom, "Lycée")
        self.assertEqual(inscription.nb_equipes_pratique, 0)
        self.assertEqual(self.anonymats(inscription), [1, 2])

    def test_creation_annulee_si_le_rattachement_du_groupe_echoue(self):
        with (
            patch(
                "inscription.services.olympiades.inscrire_groupe_olympiades_a_epreuve",
                side_effect=IntegrityError("Échec du rattachement"),
            ),
            self.assertLogs("inscription.views_olympiades", level="ERROR"),
        ):
            reponse = self.creer(equipes=2)

        self.assertContains(reponse, "L’inscription n’a pas été enregistrée.")
        self.assertFalse(Etablissement.objects.exists())
        self.assertFalse(InscriptionOlympiades.objects.exists())
        self.assertFalse(AnonymatEpreuveEcrite.objects.exists())
        self.assertFalse(GroupeParticipant.objects.exists())
        self.assertFalse(
            CompteurParticipantsAssocies.objects.filter(organisateur=self.referent).exists()
        )
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(self.creer(equipes=2).status_code, 302)

    def test_modification_annulee_si_le_rattachement_du_groupe_echoue(self):
        self.assertEqual(self.creer(equipes=1).status_code, 302)
        inscription = InscriptionOlympiades.objects.get()
        with (
            patch(
                "inscription.services.olympiades.inscrire_groupe_olympiades_a_epreuve",
                side_effect=IntegrityError("Échec du rattachement"),
            ),
            self.assertLogs("inscription.views_olympiades", level="ERROR"),
        ):
            reponse = self.modifier(inscription, nb_candidats=3, equipes=1)

        self.assertContains(reponse, "Les modifications n’ont pas été enregistrées.")
        inscription.refresh_from_db()
        self.assertEqual(inscription.nb_candidats_ecrit, 2)
        self.assertEqual(inscription.nb_equipes_pratique, 1)
        self.assertEqual(self.anonymats(inscription), [1, 2])
        self.assertEqual(inscription.groupes_associes.count(), 1)
        self.assertEqual(GroupeParticipant.objects.count(), 1)
        self.assertEqual(User.objects.count(), 2)
        self.assertEqual(
            CompteurParticipantsAssocies.objects.get(
                organisateur=self.referent
            ).nb_participants_associes,
            1,
        )
