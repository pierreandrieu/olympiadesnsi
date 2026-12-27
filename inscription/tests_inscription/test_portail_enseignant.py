import csv
from datetime import timedelta
from io import BytesIO, StringIO
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve
from inscription.models import (
    Etablissement,
    InscripteurExterne,
    InscriptionAnnales,
    InscriptionExterne,
    InscriptionOlympiades,
    InscriptionOlympiadesGroupe,
)
from inscription.services.export import exporter_identifiants_annales
from inscription.services.portail import preparer_inscriptions_portail
from inscription.utils import calculer_nombre_inscrits
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class PortailEnseignantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        referent = User.objects.create_user(username="referent")
        debut = timezone.now()
        epreuves = {
            "referent": referent,
            "date_debut": debut,
            "date_fin": debut + timedelta(hours=1),
        }
        annale = Epreuve.objects.create(nom="Annale", **epreuves)
        cls.epreuve = Epreuve.objects.create(nom="Épreuve", annale=annale, **epreuves)
        cls.enseignant = InscripteurExterne.objects.create(email="prof@example.org")
        cls.lien = InscriptionExterne.objects.create(
            epreuve=cls.epreuve,
            inscripteur=cls.enseignant,
            token="lien-pour-les-tests",
        )
        etablissement = Etablissement.objects.create(code_uai="0911577V", nom="Lycée")
        cls.inscription = InscriptionOlympiades.objects.create(
            epreuve=cls.epreuve,
            etablissement=etablissement,
            code_uai=etablissement.code_uai,
            email_enseignant=cls.enseignant.email,
            nb_equipes_pratique=10,
        )
        InscriptionOlympiades.objects.create(
            epreuve=cls.epreuve,
            etablissement=etablissement,
            code_uai=etablissement.code_uai,
            email_enseignant="autre@example.org",
        )
        cls.inscription_annales = InscriptionAnnales.objects.create(
            epreuve=cls.epreuve,
            email_enseignant=cls.enseignant.email,
        )
        groupes = [
            GroupeParticipant.objects.create(
                nom=nom, referent=referent, inscription_externe=cls.lien
            )
            for nom in ("Pratique 1", "Pratique 2", "Lot 1", "Lot 2")
        ]
        for numero, groupe in enumerate(groupes[:2], start=1):
            InscriptionOlympiadesGroupe.objects.create(
                inscription=cls.inscription,
                groupe=groupe,
                type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
                numero=numero,
            )
        cls.inscription_annales.groupes_associes.add(*groupes[2:])
        cls.groupe_pratique, cls.groupe_annales = groupes[0], groupes[2]
        cls.equipe = User.objects.create_user(username="equipe_1", password=None)
        for groupe in (cls.groupe_pratique, cls.groupe_annales):
            ParticipantEstDansGroupe.objects.create(groupe=groupe, utilisateur=cls.equipe)

    def test_portail_compte_les_membres_en_trois_requetes(self):
        for nombre in (1, 2):
            if nombre == 2:
                autre_equipe = User.objects.create_user(username="equipe_2")
                ParticipantEstDansGroupe.objects.bulk_create(
                    [
                        ParticipantEstDansGroupe(
                            groupe=self.groupe_pratique, utilisateur=autre_equipe
                        ),
                        ParticipantEstDansGroupe(
                            groupe=self.groupe_annales, utilisateur=autre_equipe
                        ),
                    ]
                )
            with self.assertNumQueries(3):
                contexte = preparer_inscriptions_portail(self.epreuve, self.enseignant.email)
                (inscription,) = contexte["inscriptions"]
                (inscription_annales,) = contexte["inscriptions_annales"]
                self.assertEqual(inscription.nb_equipes_pratique_total, nombre)
                self.assertEqual(
                    [lien.nombre_equipes for lien in inscription.groupes_pratique], [nombre, 0]
                )
                self.assertEqual(inscription_annales.nb_lots, 2)
                self.assertEqual(inscription_annales.nb_equipes_total, nombre)
            self.assertEqual(self.groupe_pratique.get_nombre_participants(), nombre)
            with self.assertNumQueries(1):
                self.assertEqual(
                    calculer_nombre_inscrits(self.epreuve, self.enseignant), 2 * nombre
                )

        reponse = self.client.get(reverse("olympiades_portail", args=[self.lien.token]))
        self.assertNotContains(reponse, "Pratique 1")
        self.assertContains(reponse, "Groupe 1 : 2 équipes")

    def test_zip_annales_en_deux_requetes_et_csv_par_lot(self):
        with self.assertNumQueries(2):
            exporter_identifiants_annales(self.inscription_annales)
        url = reverse(
            "annales_telecharger_zip", args=[self.lien.token, self.inscription_annales.pk]
        )
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse["Content-Type"], "application/zip")
        with ZipFile(BytesIO(reponse.content)) as archive:
            noms = [f"annales_{self.epreuve.pk}_groupe_{index:03d}.csv" for index in (1, 2)]
            self.assertEqual(archive.namelist(), noms)
            lignes = [
                list(csv.reader(StringIO(archive.read(nom).decode()), delimiter=";"))
                for nom in noms
            ]
            self.assertEqual(lignes[0][0], ["username", "code_activation"])
        self.assertEqual(lignes[0][1][0], "equipe_1")
        self.assertRegex(lignes[0][1][1], r"^[A-HJ-NP-Z2-9]{4}(?:-[A-HJ-NP-Z2-9]{4}){2}$")
        self.assertEqual(lignes[1], [["username", "code_activation"]])
