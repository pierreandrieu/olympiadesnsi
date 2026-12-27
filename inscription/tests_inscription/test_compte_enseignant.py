from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from epreuve.models import Epreuve
from inscription.models import (
    CompteEnseignant, Etablissement, InscripteurExterne, InscriptionAnnales,
    InscriptionExterne, InscriptionOlympiades, InscriptionOlympiadesGroupe,
)
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


@override_settings(RATELIMIT_ENABLE=False, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class CompteEnseignantTests(TestCase):
    mot_de_passe = "UnAcces!Solide-74"
    nouveau_mot_de_passe = "Encore!PlusFort-85"

    @classmethod
    def setUpTestData(cls):
        debut = timezone.now()
        referent = User.objects.create_user(username="organisateur")
        cls.epreuve = Epreuve.objects.create(
            nom="Concours", referent=referent, date_debut=debut, date_fin=debut + timedelta(hours=2),
        )
        cls.autre_epreuve = Epreuve.objects.create(
            nom="Autre concours", referent=referent, date_debut=debut, date_fin=debut + timedelta(hours=2),
        )
        cls.prof = InscripteurExterne.objects.create(email="prof@example.org")
        cls.autre_prof = InscripteurExterne.objects.create(email="autre@example.org")
        cls.lien = InscriptionExterne.objects.create(
            epreuve=cls.epreuve, inscripteur=cls.prof, token="lien-prof-verifie",
        )
        cls.autre_lien = InscriptionExterne.objects.create(
            epreuve=cls.epreuve, inscripteur=cls.autre_prof, token="autre-lien",
        )
        etablissement = Etablissement.objects.create(code_uai="0911577V", nom="Mon lycée")
        autre_etablissement = Etablissement.objects.create(code_uai="0911578V", nom="Autre lycée")
        cls.inscription = InscriptionOlympiades.objects.create(
            epreuve=cls.epreuve, etablissement=etablissement, code_uai=etablissement.code_uai,
            email_enseignant=cls.prof.email, nb_equipes_pratique=1,
        )
        cls.inscription_autre = InscriptionOlympiades.objects.create(
            epreuve=cls.epreuve, etablissement=autre_etablissement, code_uai=autre_etablissement.code_uai,
            email_enseignant=cls.autre_prof.email, nb_equipes_pratique=1,
        )
        role, _ = Group.objects.get_or_create(name="Participant")
        for indice, inscription in enumerate((cls.inscription, cls.inscription_autre), start=1):
            groupe = GroupeParticipant.objects.create(nom=f"Groupe interne {indice}", referent=referent)
            InscriptionOlympiadesGroupe.objects.create(
                inscription=inscription, groupe=groupe,
                type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
            )
            equipe = User.objects.create_user(username=f"equipe-{indice}")
            equipe.groups.add(role)
            ParticipantEstDansGroupe.objects.create(groupe=groupe, utilisateur=equipe)
            if indice == 1:
                cls.equipe = equipe
            else:
                cls.autre_equipe = equipe
        cls.annales_autre_epreuve = InscriptionAnnales.objects.create(
            epreuve=cls.autre_epreuve, email_enseignant=cls.prof.email,
        )

    def setUp(self):
        # Le projet charge actuellement OLYMPIADES_EPREUVE_ID depuis son module settings.
        configuration = patch("olympiadesnsi.settings.OLYMPIADES_EPREUVE_ID", self.epreuve.pk)
        configuration.start()
        self.addCleanup(configuration.stop)
        limite = patch("olympiadesnsi.settings.OLYMPIADES_DATE_LIMITE_INSCRIPTION", None)
        limite.start()
        self.addCleanup(limite.stop)

    def definir(self, token=None, mot_de_passe=None, client=None):
        token = token or self.lien.token
        mot_de_passe = mot_de_passe or self.mot_de_passe
        return (client or self.client).post(
            reverse("olympiades_definir_compte_enseignant", args=[token]),
            {"new_password1": mot_de_passe, "new_password2": mot_de_passe,
             "email": "adresse-qui-ne-doit-pas-etre-utilisee@example.org"},
        )

    def connexion(self, client, email=None, mot_de_passe=None):
        return client.post(reverse("olympiades_connexion_enseignant"), {
            "email": email or self.prof.email, "password": mot_de_passe or self.mot_de_passe,
        })

    def test_le_lien_reste_utilisable_sans_creer_de_compte(self):
        reponse = self.client.get(reverse("olympiades_portail", args=[self.lien.token]))
        self.assertContains(reponse, "Créer mon compte")
        self.assertEqual(reponse.context["role_navigation"], "enseignant")
        self.assertEqual(reponse.context["token_navigation"], self.lien.token)
        self.assertContains(reponse, "Mon lycée")
        self.assertNotContains(reponse, "Autre lycée")
        self.assertFalse(CompteEnseignant.objects.exists())

    def test_creation_depuis_lien_verifie_et_connexion_directe(self):
        # Un compte homonyme préexistant ne doit jamais être repris ou modifié.
        homonyme = User.objects.create_user(username=self.prof.email, password="AncienMotDePasse!19")
        self.assertRedirects(self.definir(), reverse("olympiades_portail", args=["compte"]))
        page = self.client.get(reverse("donnees_personnelles"))
        self.assertContains(page, f'href="{reverse("olympiades_portail", args=["compte"])}"')
        self.assertContains(page, 'aria-label="Navigation principale"')
        compte = CompteEnseignant.objects.get(inscripteur=self.prof)
        self.assertNotEqual(compte.utilisateur_id, homonyme.pk)
        self.assertTrue(compte.utilisateur.check_password(self.mot_de_passe))
        self.assertFalse(compte.utilisateur.groups.exists())
        self.assertFalse(compte.utilisateur.is_staff)
        self.lien.refresh_from_db()
        self.assertTrue(self.lien.token_est_utilise)
        reponse = self.client.get(reverse("olympiades_portail", args=["compte"]))
        self.assertContains(reponse, "Mon lycée")
        self.assertNotContains(reponse, "Autre lycée")
        self.assertNotContains(reponse, "Créer mon compte")
        self.assertContains(reponse, "Se déconnecter")
        homonyme.refresh_from_db()
        self.assertTrue(homonyme.check_password("AncienMotDePasse!19"))
        self.client.post(reverse("olympiades_deconnexion_enseignant"))
        autre_navigateur = Client()
        self.assertRedirects(self.connexion(autre_navigateur, email=self.prof.email.upper()),
                             reverse("olympiades_portail", args=["compte"]))

    def test_compte_non_autorise_hors_perimetre(self):
        self.definir()
        for nom, identifiant in (
            ("olympiades_editer_inscription", self.inscription_autre.pk),
            ("olympiades_associer_codes", self.inscription_autre.pk),
            ("olympiades_telecharger_zip", self.inscription_autre.pk),
            ("annales_telecharger_zip", self.annales_autre_epreuve.pk),
        ):
            self.assertEqual(self.client.get(reverse(nom, args=["compte", identifiant])).status_code, 404)
        self.assertEqual(self.client.post(reverse("olympiades_reset_mot_de_passe",
                                                args=["compte", self.autre_equipe.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("olympiades_telecharger_zip",
                                               args=["compte", self.inscription.pk])).status_code, 200)
        reponse = self.client.get(reverse("olympiades_mots_de_passe", args=["compte"]))
        self.assertContains(reponse, self.equipe.username)
        self.assertNotContains(reponse, self.autre_equipe.username)
        self.assertIn("no-store", reponse["Cache-Control"])

    def test_url_compte_ne_donne_aucun_droit_a_un_visiteur_ou_eleve(self):
        url = reverse("olympiades_portail", args=["compte"])
        self.assertRedirects(self.client.get(url), reverse("olympiades_connexion_enseignant"))
        self.client.force_login(self.equipe)
        self.assertRedirects(self.client.get(url), reverse("olympiades_connexion_enseignant"))

    def test_lien_expire_ne_cree_pas_un_compte(self):
        InscriptionExterne.objects.filter(pk=self.lien.pk).update(date_creation=timezone.now() - timedelta(days=2))
        self.assertTemplateUsed(self.definir(), "inscription/erreur_lien_expire.html")
        self.assertFalse(CompteEnseignant.objects.exists())

    def test_mot_de_passe_oublie_avec_nouveau_lien(self):
        self.definir()
        ancien_navigateur = Client()
        self.connexion(ancien_navigateur)
        nouveau_lien = InscriptionExterne.objects.create(
            epreuve=self.epreuve, inscripteur=self.prof, token="lien-recuperation",
        )
        self.assertEqual(self.definir(token=nouveau_lien.token,
                                     mot_de_passe=self.nouveau_mot_de_passe, client=Client()).status_code, 302)
        self.assertEqual(CompteEnseignant.objects.count(), 1)
        self.assertEqual(self.connexion(Client()).status_code, 200)
        self.assertEqual(self.connexion(Client(), mot_de_passe=self.nouveau_mot_de_passe).status_code, 302)
        self.assertRedirects(ancien_navigateur.get(reverse("olympiades_portail", args=["compte"])),
                             reverse("olympiades_connexion_enseignant"))

    def test_formulaires_enseignants_protegent_referent_externe(self):
        connexion = self.client.get(reverse("olympiades_connexion_enseignant"))
        definir = self.client.get(reverse("olympiades_definir_compte_enseignant", args=[self.lien.token]))
        self.assertEqual(connexion["Referrer-Policy"], "same-origin")
        self.assertEqual(definir["Referrer-Policy"], "same-origin")

    def test_creation_protegee_par_csrf_et_pas_par_get(self):
        url = reverse("olympiades_definir_compte_enseignant", args=[self.lien.token])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertFalse(CompteEnseignant.objects.exists())
        self.assertEqual(Client(enforce_csrf_checks=True).post(url, {
            "new_password1": self.mot_de_passe, "new_password2": self.mot_de_passe,
        }).status_code, 403)

    def test_compte_desactive_ne_peut_pas_se_connecter_ni_etre_reactive_par_lien(self):
        self.definir()
        compte = CompteEnseignant.objects.get(inscripteur=self.prof)
        User.objects.filter(pk=compte.utilisateur_id).update(is_active=False)
        self.assertEqual(self.connexion(Client()).status_code, 200)
        nouveau_lien = InscriptionExterne.objects.create(
            epreuve=self.epreuve, inscripteur=self.prof, token="lien-compte-desactive",
        )
        self.assertEqual(self.definir(token=nouveau_lien.token, client=Client()).status_code, 403)

    def test_guide_conserve_le_mode_d_acces(self):
        for token in (self.lien.token, "compte"):
            if token == "compte":
                self.definir()
            portail = reverse("olympiades_portail", args=[token])
            guide = reverse("olympiades_guide_portail", args=[token])
            self.assertContains(self.client.get(portail), guide)
            reponse = self.client.get(guide)
            self.assertContains(reponse, portail)
            self.assertIn("no-store", reponse["Cache-Control"])
            self.assertEqual(self.client.get(portail).status_code, 200)

    def test_guide_prive_ne_donne_pas_acces_au_portail(self):
        self.assertRedirects(
            self.client.get(reverse("olympiades_guide_portail", args=["compte"])),
            reverse("olympiades_connexion_enseignant"),
        )
        self.assertEqual(self.client.get(reverse("olympiades_guide")).status_code, 200)
