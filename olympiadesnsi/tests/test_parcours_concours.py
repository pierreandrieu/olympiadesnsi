import csv
import json
from datetime import timedelta
from io import BytesIO, StringIO
from unittest import skipUnless
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

from django.contrib.auth.models import Group, User
from django.core import mail
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve, UserEpreuve, UserExercice
from inscription.models import InscriptionAnnales, InscriptionExterne, InscriptionOlympiades


@skipUnless(
    connection.vendor == "postgresql", "L'inscription à l'écrit utilise les verrous PostgreSQL."
)
@override_settings(
    CAPTCHA=False,
    RATELIMIT_ENABLE=False,
    OLYMPIADES_DATE_LIMITE_INSCRIPTION=None,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class ParcoursConcoursTests(TestCase):
    mot_de_passe = "Phrase-Test!239"

    def setUp(self):
        organisateur = User.objects.create_user(username="organisateur", password=self.mot_de_passe)
        role, _ = Group.objects.get_or_create(name="Organisateur")
        organisateur.groups.add(role)
        Group.objects.get_or_create(name="Participant")

        self.organisateur = Client(enforce_csrf_checks=True)
        self.enseignant = Client(enforce_csrf_checks=True)
        self.assertRedirection(
            self.poster_formulaire(
                self.organisateur,
                reverse("login_organisateur"),
                {"username": "organisateur", "password": self.mot_de_passe},
            ),
            reverse("espace_organisateur"),
        )

        debut = timezone.now() - timedelta(minutes=5)
        self.assertRedirection(
            self.poster_formulaire(
                self.organisateur,
                reverse("creer_epreuve"),
                {
                    "nom": "Édition miniature",
                    "date_debut": debut.isoformat(),
                    "date_fin": (debut + timedelta(hours=2)).isoformat(),
                    "duree": 45,
                    "temps_limite": "on",
                    "inscription_externe": "on",
                    "domaines_autorises": "@example.org",
                },
            ),
            reverse("espace_organisateur"),
        )
        self.epreuve = Epreuve.objects.get(nom="Édition miniature")
        self.assertRedirection(
            self.poster_formulaire(
                self.organisateur,
                reverse("creer_exercice", args=[self.epreuve.hashid]),
                {
                    "titre": "Le résultat",
                    "enonce": "Renvoyer le résultat attendu.",
                    "code_a_soumettre": "python",
                    "nombre_max_soumissions": 2,
                    "avec_jeu_de_test": "on",
                    "jeux_de_test": "Entrée fictive",
                    "resultats_jeux_de_test": "42",
                },
            ),
            reverse("espace_organisateur"),
        )
        self.exercice = self.epreuve.exercices.get()
        self.assertEqual(self.exercice.jeux_de_test.get().reponse, "42")

    def assertRedirection(self, reponse, destination):
        self.assertRedirects(reponse, destination, fetch_redirect_response=False)

    def poster_formulaire(self, client, url, champs):
        page = client.get(url)
        self.assertEqual(page.status_code, 200)
        return client.post(
            url,
            {
                **champs,
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            },
        )

    def obtenir_lien(self, client, identifiant):
        url = reverse("olympiades_demande_lien")
        with (
            patch("inscription.views_olympiades.settings.OLYMPIADES_EPREUVE_ID", self.epreuve.pk),
            patch("inscription.forms.settings.CAPTCHA", False),
        ):
            reponse = self.poster_formulaire(
                client,
                url,
                {
                    "identifiant": identifiant,
                    "domaine_academique": "@example.org",
                    "consentement": "on",
                },
            )
        self.assertTemplateUsed(reponse, "inscription/olympiades_confirmation_envoi_lien.html")
        courriel = mail.outbox[-1]
        self.assertEqual(courriel.to, [f"{identifiant}@example.org"])
        lien = next(ligne for ligne in courriel.body.splitlines() if ligne.startswith("http"))
        return urlsplit(lien).path

    def inscrire_et_recuperer_identifiants(self):
        portail = self.obtenir_lien(self.enseignant, "enseignant")
        token = portail.rstrip("/").split("/")[-1]
        url = reverse("olympiades_nouvelle_inscription", args=[token])
        self.assertRedirection(
            self.poster_formulaire(
                self.enseignant,
                url,
                {
                    "code_uai": "0911577V",
                    "nom_etablissement": "Lycée de test",
                    "commune": "Ville",
                    "email_etablissement": "lycee@example.org",
                    "nom_enseignant": "Enseignant de test",
                    "nb_candidats_ecrit": 2,
                    "nb_equipes_pratique": 2,
                },
            ),
            portail,
        )
        inscription = InscriptionOlympiades.objects.get()
        self.assertContains(self.enseignant.get(portail), "Lycée de test")
        url_zip = reverse("olympiades_telecharger_zip", args=[token, inscription.pk])
        contenu = self.enseignant.get(url_zip)
        self.assertEqual(contenu.status_code, 200)
        with ZipFile(BytesIO(contenu.content)) as archive:
            papier = archive.read("0911577V_anonymat_epreuve_ecrite.csv").decode()
            equipes = archive.read("0911577V_identifiants_pratique_001.csv").decode()
        self.assertEqual(papier.splitlines(), ["identifiant_ecrit", "0911577V001", "0911577V002"])
        lignes = list(csv.DictReader(StringIO(equipes), delimiter=";"))
        identifiants = {ligne["username"]: ligne["code_activation"] for ligne in lignes}
        self.assertEqual(len(identifiants), 2)
        return identifiants

    def connecter_equipe(self, identifiant, code):
        client = Client(enforce_csrf_checks=True)
        activation = reverse("set_password", args=[identifiant])
        self.assertRedirection(
            self.poster_formulaire(
                client,
                activation,
                {
                    "code_activation": code,
                    "new_password1": self.mot_de_passe,
                    "new_password2": self.mot_de_passe,
                },
            ),
            reverse("espace_participant"),
        )
        self.assertContains(client.get(reverse("espace_participant")), self.epreuve.nom)
        return client

    def soumettre(self, client, solution):
        return client.post(
            reverse("soumettre", args=[self.epreuve.hashid]),
            {
                "exercice_id": self.exercice.pk,
                "code_soumis": f"print({solution})",
                "solution_instance": solution,
            },
            content_type="application/json",
            headers={"X-CSRFToken": client.cookies["csrftoken"].value},
        )

    def test_edition_miniature_de_l_inscription_a_la_correction(self):
        liens = self.inscrire_et_recuperer_identifiants()
        premiere, deuxieme = liens
        equipes = [self.connecter_equipe(identifiant, code) for identifiant, code in liens.items()]
        url_ouverture = reverse("afficher_epreuve", args=[self.epreuve.hashid])
        for equipe in equipes:
            reponse = equipe.get(url_ouverture)
            self.assertContains(reponse, 'id="exercises-data"')
            self.assertEqual(
                json.loads(reponse.context["exercices_json"])[0]["instance_de_test"],
                "Entrée fictive",
            )

        premier_debut = UserEpreuve.objects.get(
            participant__username=premiere, epreuve=self.epreuve
        ).debut_epreuve
        self.assertIsNotNone(premier_debut)
        self.assertFalse(self.soumettre(equipes[0], "41").json()["reponse_valide"])
        reprise = equipes[0].get(url_ouverture)
        exercices = json.loads(reprise.context["exercices_json"])
        self.assertEqual(exercices[0]["code_enregistre"], "print(41)")
        self.assertEqual(exercices[0]["nb_soumissions_restantes"], 1)
        self.assertEqual(
            UserEpreuve.objects.get(
                participant__username=premiere, epreuve=self.epreuve
            ).debut_epreuve,
            premier_debut,
        )

        correcte = self.soumettre(equipes[0], "42").json()
        self.assertTrue(correcte["reponse_valide"])
        self.assertEqual(correcte["nb_soumissions_restantes"], 0)
        self.assertEqual(self.soumettre(equipes[0], "43").status_code, 403)
        self.assertFalse(self.soumettre(equipes[1], "0").json()["reponse_valide"])
        self.assertEqual(UserExercice.objects.get(participant__username=premiere).nb_soumissions, 2)

        url_correction = reverse("rendus_participants", args=[self.epreuve.hashid])
        correction = self.organisateur.get(url_correction)
        self.assertEqual(correction.status_code, 200)
        self.assertEqual(correction.context["total_participants"], 2)
        self.assertEqual(
            {
                ligne["username"]: ligne["bonnes_reponses"]
                for ligne in correction.context["participants"]
            },
            {premiere: 1, deuxieme: 0},
        )
        for classement in ("exercice", "participant"):
            url = reverse("export_data", args=[self.epreuve.hashid, classement])
            reponse = self.organisateur.get(url)
            self.assertEqual(reponse.status_code, 200)
            with ZipFile(BytesIO(reponse.content)) as archive:
                resume = csv.DictReader(
                    StringIO(archive.read("resume_epreuve.tsv").decode()),
                    delimiter="\t",
                )
                self.assertEqual(
                    {ligne["username"]: ligne["nombre de bonnes reponses"] for ligne in resume},
                    {premiere: "1", deuxieme: "0"},
                )
                self.assertTrue(
                    any(archive.read(nom) == b"print(42)" for nom in archive.namelist())
                )

    def test_un_lien_expire_ne_permet_pas_de_rouvrir_le_portail(self):
        portail = self.obtenir_lien(self.enseignant, "enseignant")
        InscriptionExterne.objects.update(date_creation=timezone.now() - timedelta(days=2))
        self.assertTemplateUsed(self.enseignant.get(portail), "inscription/erreur_lien_expire.html")

    def test_annales_un_lot_depuis_le_portail_jusqu_au_zip(self):
        ancien_sujet = Epreuve.objects.create(
            nom="Sujet d’entraînement",
            referent=self.epreuve.referent,
            date_debut=self.epreuve.date_debut,
            date_fin=self.epreuve.date_fin,
        )
        self.epreuve.annale = ancien_sujet
        self.epreuve.save(update_fields=["annale"])
        portail = self.obtenir_lien(self.enseignant, "enseignant")
        token = portail.rstrip("/").split("/")[-1]
        url = reverse("annales_inscrire", args=[token])
        self.assertRedirection(
            self.poster_formulaire(self.enseignant, url, {"nb_equipes": 2}), portail
        )

        inscription = InscriptionAnnales.objects.get(epreuve=self.epreuve)
        reponse = self.enseignant.get(
            reverse("annales_telecharger_zip", args=[token, inscription.pk])
        )
        self.assertEqual(reponse.status_code, 200)
        with ZipFile(BytesIO(reponse.content)) as archive:
            (fichier,) = archive.namelist()
            lignes = list(csv.DictReader(StringIO(archive.read(fichier).decode()), delimiter=";"))
        identifiants = [ligne["username"] for ligne in lignes]
        self.assertTrue(all(ligne["code_activation"] for ligne in lignes))
        self.assertEqual(len(set(identifiants)), 2)
        self.assertCountEqual(
            UserEpreuve.objects.filter(epreuve=ancien_sujet).values_list(
                "participant__username", flat=True
            ),
            identifiants,
        )

    def test_le_professeur_recupere_un_nouveau_code_apres_reinitialisation(self):
        liens = self.inscrire_et_recuperer_identifiants()
        identifiant, ancien_code = next(iter(liens.items()))
        self.connecter_equipe(identifiant, ancien_code)

        (inscription_externe,) = InscriptionExterne.objects.filter(epreuve=self.epreuve)
        compte = User.objects.get(username=identifiant)
        reset = reverse(
            "olympiades_reset_mot_de_passe", args=[inscription_externe.token, compte.pk]
        )
        mots_de_passe = reverse("olympiades_mots_de_passe", args=[inscription_externe.token])
        self.assertEqual(self.enseignant.get(mots_de_passe).status_code, 200)
        reponse = self.enseignant.post(
            reset, {"csrfmiddlewaretoken": self.enseignant.cookies["csrftoken"].value}
        )
        self.assertRedirection(reponse, mots_de_passe)

        inscription = InscriptionOlympiades.objects.get()
        export = reverse(
            "olympiades_telecharger_zip", args=[inscription_externe.token, inscription.pk]
        )
        reponse = self.enseignant.get(export)
        with ZipFile(BytesIO(reponse.content)) as archive:
            equipes = archive.read("0911577V_identifiants_pratique_001.csv").decode()
        nouveaux_codes = {
            ligne["username"]: ligne["code_activation"]
            for ligne in csv.DictReader(StringIO(equipes), delimiter=";")
        }
        self.assertNotEqual(nouveaux_codes[identifiant], ancien_code)
        url_activation = reverse("set_password", args=[identifiant])
        reponse = self.poster_formulaire(
            Client(enforce_csrf_checks=True),
            url_activation,
            {
                "code_activation": ancien_code,
                "new_password1": self.mot_de_passe,
                "new_password2": self.mot_de_passe,
            },
        )
        self.assertContains(reponse, "Code d’activation invalide.")
        self.connecter_equipe(identifiant, nouveaux_codes[identifiant])
