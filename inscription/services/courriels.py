"""Envoie les identifiants au contact de l'inscription externe."""

from django.conf import settings
from django.core.mail import EmailMessage

from participants.models import GroupeParticipant
from participants.services.groupes import csv_identifiants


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
