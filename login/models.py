from django.conf import settings
from django.db import models


class PremiereConnexionEquipe(models.Model):
    """Première connexion observée depuis l'activation du suivi."""

    equipe = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name="premiere_connexion_equipe")
    date = models.DateTimeField()

    class Meta:
        verbose_name = "première connexion enregistrée"
        verbose_name_plural = "premières connexions enregistrées"
