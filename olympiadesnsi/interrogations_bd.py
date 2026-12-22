from django.contrib.auth.models import User

from epreuve.models import Epreuve


def user_est_inscrit_a_epreuve(user: User, epreuve: Epreuve) -> bool:
    """
    Vérifie si un utilisateur est inscrit à une épreuve.
    :param user: L'Utilisateur (django.contrib.auth.models.User)
    :param epreuve: L'épreuve (epreuve.models.Epreuve)
    :return: True si l'utilisateur est inscrit à l'épreuve, False sinon.
    """
    if not user.groups.filter(name='Participant').exists():
        return False  # Sortie anticipée si l'utilisateur n'est pas un participant

    return epreuve.inscrits.filter(pk=user.pk).exists()
