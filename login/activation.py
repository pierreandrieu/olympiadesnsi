"""Codes temporaires de première connexion pour les équipes."""

import csv
from base64 import b32encode
from collections.abc import Iterable
from io import StringIO

from django.contrib.auth.models import User
from django.utils.crypto import constant_time_compare, salted_hmac

ALPHABET_BASE32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
ALPHABET_LISIBLE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TRANSLITTERATION = str.maketrans(ALPHABET_BASE32, ALPHABET_LISIBLE)


def comptes_equipes():
    return User.objects.filter(
        is_active=True,
        is_staff=False,
        is_superuser=False,
        groups__name="Participant",
    ).exclude(groups__name="Organisateur")


def code_activation_equipe(equipe: User) -> str:
    if (
        not equipe.is_active
        or equipe.is_staff
        or equipe.is_superuser
        or equipe.has_usable_password()
    ):
        return ""
    # Le marqueur de mot de passe inutilisable change à chaque réinitialisation.
    empreinte = salted_hmac(
        "olympiadesnsi.login.code_activation_equipe.v1",
        f"{equipe.pk}:{equipe.password}",
        algorithm="sha256",
    ).digest()
    code = b32encode(empreinte).decode("ascii")[:12].translate(TRANSLITTERATION)
    return "-".join((code[:4], code[4:8], code[8:]))


def code_activation_est_valide(equipe: User, saisie: str) -> bool:
    attendu = code_activation_equipe(equipe)
    saisi = saisie.upper().replace(" ", "").replace("-", "")
    return bool(attendu) and constant_time_compare(attendu.replace("-", ""), saisi)


def csv_acces_equipes(equipes: Iterable[User], *, entete="username", separateur=";") -> str:
    tampon = StringIO()
    redacteur = csv.writer(tampon, delimiter=separateur)
    redacteur.writerow([entete, "code_activation"])
    redacteur.writerows((equipe.username, code_activation_equipe(equipe)) for equipe in equipes)
    return tampon.getvalue()
