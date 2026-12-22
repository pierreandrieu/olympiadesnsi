"""Crée et supprime des groupes, et prépare leurs listes d'identifiants."""

import csv
from collections.abc import Iterable
from io import StringIO

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import EmailMessage
from django.db import transaction

from inscription.utils import save_users
from participants.models import GroupeParticipant
from login.utils import genere_participants_uniques


def creer_groupe(referent: User, nom: str, nombre_participants: int) -> list[str] | None:
    groupe, cree = GroupeParticipant.objects.get_or_create(
        referent=referent, nom=nom
    )
    if not cree:
        return None

    identifiants = genere_participants_uniques(referent, nombre_participants)
    save_users(groupe.pk, identifiants)
    return identifiants


@transaction.atomic
def supprimer_groupe_et_comptes_exclusifs(groupe: GroupeParticipant) -> None:
    for participant in groupe.participants_exclusifs():
        participant.delete()
    groupe.delete()


def csv_identifiants(identifiants: Iterable[str], entete: str) -> str:
    tampon = StringIO()
    redacteur = csv.writer(tampon)
    redacteur.writerow([entete])
    redacteur.writerows((identifiant,) for identifiant in identifiants)
    return tampon.getvalue()


def envoyer_identifiants(groupe: GroupeParticipant) -> str | None:
    destinataire = groupe.email_contact
    if not destinataire:
        return None

    nom_epreuve = groupe.inscription_externe.epreuve.nom
    courriel = EmailMessage(
        subject=f"Liste des comptes pour l’épreuve {nom_epreuve}",
        body=(
            "Bonjour,\n\n"
            f"Veuillez trouver en pièce jointe la liste des comptes associés à l’épreuve « {nom_epreuve} ».\n\n"
            "Bien cordialement,\n"
            "L'équipe des Olympiades de NSI"
        ),
        from_email=f"{settings.ADMIN_NAME} <{settings.EMAIL_HOST_USER}>",
        to=[destinataire],
    )
    courriel.attach(
        "liste_participants.csv",
        csv_identifiants(groupe.identifiants_participants(), "username"),
        "text/csv",
    )
    courriel.send()
    return destinataire
