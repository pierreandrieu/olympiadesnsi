"""Gère les groupes et leurs comptes participants."""

import csv
from collections.abc import Iterable
from io import StringIO

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, User
from django.db import transaction

from login.utils import genere_participants_uniques
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


def creer_comptes_du_groupe(groupe: GroupeParticipant, identifiants: list[str]) -> list[User]:
    """Ajoute les comptes et leurs appartenances dans la transaction de l'appelant."""
    role_participant = Group.objects.get(name="Participant")
    participants = User.objects.bulk_create(
        [
            User(username=identifiant, password=make_password(None), is_active=True)
            for identifiant in identifiants
        ]
    )

    appartenance_role = User.groups.through
    appartenance_role.objects.bulk_create(
        [
            appartenance_role(user_id=participant.pk, group_id=role_participant.pk)
            for participant in participants
        ]
    )
    ParticipantEstDansGroupe.objects.bulk_create(
        [
            ParticipantEstDansGroupe(utilisateur=participant, groupe=groupe)
            for participant in participants
        ]
    )
    return participants


@transaction.atomic
def creer_groupe(referent: User, nom: str, nombre_participants: int) -> list[str] | None:
    groupe, cree = GroupeParticipant.objects.get_or_create(referent=referent, nom=nom)
    if not cree:
        return None

    identifiants = genere_participants_uniques(referent, nombre_participants)
    creer_comptes_du_groupe(groupe, identifiants)
    groupe.statut = "VALIDE"
    groupe.save(update_fields=["statut"])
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
