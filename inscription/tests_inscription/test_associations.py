import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from epreuve.models import Epreuve, UserEpreuve
from inscription.models import (
    AnonymatEpreuveEcrite,
    Etablissement,
    InscripteurExterne,
    InscriptionExterne,
    InscriptionOlympiades,
    InscriptionOlympiadesGroupe,
)
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class AssociationsCodesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        referent = User.objects.create_user(username="jury")
        debut = timezone.now()
        epreuve = Epreuve.objects.create(
            nom="Épreuve",
            referent=referent,
            date_debut=debut,
            date_fin=debut + timedelta(hours=1),
        )
        professeur = InscripteurExterne.objects.create(email="prof@example.org")
        autre_professeur = InscripteurExterne.objects.create(email="autre@example.org")
        cls.lien = InscriptionExterne.objects.create(
            epreuve=epreuve, inscripteur=professeur, token="lien-prof"
        )
        cls.autre_lien = InscriptionExterne.objects.create(
            epreuve=epreuve, inscripteur=autre_professeur, token="autre-lien"
        )
        etablissement = Etablissement.objects.create(code_uai="0911577V", nom="Lycée")
        cls.inscription = InscriptionOlympiades.objects.create(
            epreuve=epreuve,
            etablissement=etablissement,
            code_uai=etablissement.code_uai,
            email_enseignant=professeur.email,
            nb_equipes_pratique=2,
            nb_candidats_ecrit=4,
        )
        groupe = GroupeParticipant.objects.create(referent=referent, nom="Pratique")
        InscriptionOlympiadesGroupe.objects.create(
            inscription=cls.inscription,
            groupe=groupe,
            type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
        )
        cls.equipes = []
        for numero in (1, 2):
            compte = User.objects.create_user(
                username=f"EQUIPE{numero}", first_name="Nom non affiché"
            )
            ParticipantEstDansGroupe.objects.create(groupe=groupe, utilisateur=compte)
            cls.equipes.append(UserEpreuve.objects.create(epreuve=epreuve, participant=compte))
        externe = User.objects.create_user(username="EQUIPEX")
        cls.hors_inscription = UserEpreuve.objects.create(epreuve=epreuve, participant=externe)
        cls.codes = [
            AnonymatEpreuveEcrite.objects.create(
                epreuve=epreuve,
                etablissement=etablissement,
                inscription=cls.inscription,
                numero=numero,
            )
            for numero in range(1, 5)
        ]

    def setUp(self):
        self.url = reverse("olympiades_associer_codes", args=[self.lien.token, self.inscription.pk])

    def enregistrer(self, destinations, version=None):
        if version is None:
            version = self.client.get(self.url).context["version"]
        associations = {
            str(code.pk): str(destinations[code.pk]) if code.pk in destinations else ""
            for code in self.codes
        }
        return self.client.post(
            self.url, {"version": version, "associations": json.dumps(associations)}
        )

    def test_tableau_et_enregistrement_de_trois_codes_avec_reste(self):
        reponse = self.client.get(self.url)
        self.assertContains(reponse, "0911577V001")
        self.assertContains(reponse, "EQUIPE1")
        self.assertNotContains(reponse, "Nom non affiché")
        self.assertNotContains(reponse, "EQUIPEX")
        destinations = {code.pk: self.equipes[0].pk for code in self.codes[:3]}
        self.assertRedirects(self.enregistrer(destinations), self.url)
        reponse = self.client.get(self.url)
        self.assertEqual([len(equipe["codes"]) for equipe in reponse.context["equipes"]], [3, 0])
        self.assertEqual(
            [code["texte"] for code in reponse.context["sans_equipe"]], ["0911577V004"]
        )
        self.assertRedirects(self.enregistrer({self.codes[0].pk: self.equipes[1].pk}), self.url)
        self.assertEqual(
            list(
                self.inscription.anonymats_ecrits.order_by("numero").values_list(
                    "participation_pratique_id",
                    flat=True,
                )
            ),
            [self.equipes[1].pk, None, None, None],
        )

    def test_rejet_quatrieme_code_et_equipe_hors_inscription(self):
        reponse = self.enregistrer({code.pk: self.equipes[0].pk for code in self.codes})
        self.assertContains(reponse, "au maximum trois codes")
        reponse = self.enregistrer({self.codes[0].pk: self.hors_inscription.pk})
        self.assertContains(reponse, "qu’à une équipe de cette inscription")
        self.assertFalse(
            self.inscription.anonymats_ecrits.filter(participation_pratique__isnull=False).exists()
        )

    def test_lien_d_un_autre_professeur_et_tableau_devenu_perime(self):
        autre_url = reverse(
            "olympiades_associer_codes", args=[self.autre_lien.token, self.inscription.pk]
        )
        self.assertEqual(self.client.get(autre_url).status_code, 404)
        self.assertEqual(self.client.post(autre_url).status_code, 404)

        version = self.client.get(self.url).context["version"]
        self.assertRedirects(
            self.enregistrer({self.codes[0].pk: self.equipes[0].pk}, version), self.url
        )
        reponse = self.enregistrer({}, version)
        self.assertContains(reponse, "Les codes ou les associations ont changé")
        self.codes[0].refresh_from_db()
        self.assertEqual(self.codes[0].participation_pratique, self.equipes[0])

    def test_confirmation_meme_sans_association_et_acces_depuis_portail_et_suivi(self):
        portail = reverse("olympiades_portail", args=[self.lien.token])
        suivi = reverse("olympiades_mots_de_passe", args=[self.lien.token])
        self.assertIsNone(self.inscription.associations_confirmees_le)
        for url in (portail, suivi):
            reponse = self.client.get(url)
            self.assertContains(reponse, "Associations à faire")
            self.assertContains(reponse, self.url)
        self.assertRedirects(self.enregistrer({}), self.url)
        self.inscription.refresh_from_db()
        self.assertIsNotNone(self.inscription.associations_confirmees_le)
        for url in (portail, suivi):
            self.assertContains(self.client.get(url), "Associations confirmées")

    def test_tableau_invalide_ne_confirme_pas(self):
        self.enregistrer({self.codes[0].pk: self.hors_inscription.pk})
        self.inscription.refresh_from_db()
        self.assertIsNone(self.inscription.associations_confirmees_le)
