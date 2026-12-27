from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(RATELIMIT_ENABLE=False)
class PagesInformationTests(TestCase):
    def test_liens_publics(self):
        reponse = self.client.get(reverse("home"))
        self.assertContains(reponse, reverse("nouveautes"))
        self.assertContains(reponse, reverse("donnees_personnelles"))
        self.assertContains(self.client.get(reverse("nouveautes")), "Les nouveautés de l'édition 2027")

    @override_settings(OLYMPIADES_DONNEES_HEBERGEMENT="", OLYMPIADES_DONNEES_VALIDEE=False)
    def test_notice_provisoire(self):
        reponse = self.client.get(reverse("donnees_personnelles"))
        self.assertContains(reponse, "provisoire")
        self.assertContains(reponse, "mi-janvier 2027")
        self.assertContains(reponse, "Gravelines (France)")
        self.assertContains(reponse, "tant qu'elles sont utiles")
        self.assertContains(reponse, "Aucun travail d'élève")
        self.assertContains(reponse, "six mois")

    @override_settings(
        OLYMPIADES_DONNEES_RESPONSABLE="Institution de test",
        OLYMPIADES_DONNEES_DPD="Contact DPD de test",
        OLYMPIADES_DONNEES_HEBERGEMENT="Hébergement de test",
        OLYMPIADES_DONNEES_PRESTATAIRES="Prestataires de test",
        OLYMPIADES_DONNEES_BASES="Bases de test",
        OLYMPIADES_DONNEES_CONSERVATION="Durées de test",
        OLYMPIADES_DONNEES_DATE="27 décembre 2026",
        OLYMPIADES_DONNEES_VALIDEE=True,
    )
    def test_notice_validee_renseignee(self):
        reponse = self.client.get(reverse("donnees_personnelles"))
        self.assertContains(reponse, "Hébergement de test")
        self.assertNotContains(reponse, "provisoire")

    @override_settings(OLYMPIADES_DONNEES_HEBERGEMENT="", OLYMPIADES_DONNEES_VALIDEE=True)
    def test_validation_ne_masque_pas_information_manquante(self):
        self.assertFalse(self.client.get(reverse("donnees_personnelles")).context["notice_complete"])

    @override_settings(OLYMPIADES_DONNEES_SAUVEGARDES_ACTIVES=False)
    def test_sauvegardes_non_activees(self):
        reponse = self.client.get(reverse("donnees_personnelles"))
        self.assertContains(reponse, "est prévue")
        self.assertNotContains(reponse, "fait l'objet de sauvegardes quotidiennes")

    @override_settings(OLYMPIADES_DONNEES_SAUVEGARDES_ACTIVES=True)
    def test_sauvegardes_activees(self):
        reponse = self.client.get(reverse("donnees_personnelles"))
        self.assertContains(reponse, "fait l'objet de sauvegardes quotidiennes")

    def test_navigation_selon_role(self):
        for groupe, destination in (("Participant", "espace_participant"),
                                    ("Organisateur", "espace_organisateur")):
            utilisateur = User.objects.create_user(username=groupe)
            utilisateur.groups.add(Group.objects.get_or_create(name=groupe)[0])
            self.client.force_login(utilisateur)
            for page in ("donnees_personnelles", "diagnostic_client"):
                reponse = self.client.get(reverse(page))
                self.assertContains(reponse, 'aria-label="Navigation principale"')
                self.assertContains(reponse, f'href="{reverse(destination)}"')
                self.assertContains(reponse, f'href="{reverse("donnees_personnelles")}"', count=1)
            self.client.logout()

    def test_navigation_publique_sans_doublon_en_pied(self):
        reponse = self.client.get(reverse("home"))
        self.assertContains(reponse, 'aria-label="Navigation principale"')
        self.assertContains(reponse, f'href="{reverse("donnees_personnelles")}"', count=1)
