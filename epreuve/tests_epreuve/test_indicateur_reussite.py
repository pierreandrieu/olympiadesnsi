from django.test import SimpleTestCase

from epreuve.forms import ExerciceForm


class IndicateurReussiteTests(SimpleTestCase):
    def formulaire(self, **champs):
        return ExerciceForm(data={
            "titre": "Somme",
            "enonce": "Calculez la somme.",
            "code_a_soumettre": "python",
            "nombre_max_soumissions": 5,
            **champs,
        })

    def test_sans_jeu_de_test_le_retour_est_force_a_faux(self):
        formulaire = self.formulaire(retour_en_direct="on")
        self.assertTrue(formulaire.is_valid(), formulaire.errors)
        self.assertFalse(formulaire.cleaned_data["retour_en_direct"])

    def test_avec_jeu_de_test_le_choix_explicite_est_conserve(self):
        for valeur in ("on", ""):
            formulaire = self.formulaire(
                avec_jeu_de_test="on", retour_en_direct=valeur,
                jeux_de_test="1 2", resultats_jeux_de_test="3",
            )
            self.assertTrue(formulaire.is_valid(), formulaire.errors)
            self.assertEqual(formulaire.cleaned_data["retour_en_direct"], bool(valeur))
