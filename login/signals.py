from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.utils import timezone

from login.activation import comptes_equipes
from login.models import PremiereConnexionEquipe


@receiver(user_logged_in, dispatch_uid="login.premiere_connexion_equipe")
def enregistrer_premiere_connexion(sender, request, user, **kwargs):
    if not user.is_staff and not user.is_superuser and comptes_equipes().filter(pk=user.pk).exists():
        PremiereConnexionEquipe.objects.get_or_create(
            equipe=user, defaults={"date": timezone.now()},
        )
