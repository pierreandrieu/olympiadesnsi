import csv
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone
from django.utils.crypto import get_random_string

from epreuve.models import Epreuve, Exercice, GroupeParticipeAEpreuve, JeuDeTest
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


class Command(BaseCommand):
    help = "Crée une épreuve fictive et des comptes distincts pour le banc de charge local."

    def add_arguments(self, parser):
        parser.add_argument("--equipes", type=int, default=30)
        parser.add_argument("--exercices", type=int, default=10)
        parser.add_argument("--csv", type=Path, default=Path("tests_charge/comptes.csv"))
        parser.add_argument("--initialiser-a-l-ouverture", action="store_true")

    def handle(self, *args, **options):
        if not getattr(settings, "SIMULATION_CHARGE", False):
            raise CommandError("Utilisez --settings=olympiadesnsi.settings_charge.")
        configuration = connection.settings_dict
        if (
            configuration["NAME"] != "olympiades_charge"
            or configuration["USER"] != "olympiades_charge"
            or configuration["HOST"] != "127.0.0.1"
        ):
            raise CommandError("La base de simulation locale est obligatoire.")
        with connection.cursor() as curseur:
            curseur.execute("SELECT current_database(), current_user")
            if curseur.fetchone() != ("olympiades_charge", "olympiades_charge"):
                raise CommandError("La connexion effective ne cible pas la base de simulation.")
        self._preparer(options)

    @transaction.atomic
    def _preparer(self, options):
        if not 1 <= options["equipes"] <= 500 or not 1 <= options["exercices"] <= 50:
            raise CommandError("Choisissez entre 1 et 500 équipes et entre 1 et 50 exercices.")
        chemin = options["csv"]
        if chemin.exists():
            raise CommandError(
                f"{chemin} existe déjà. Choisissez un autre chemin pour ce scénario."
            )
        if not chemin.parent.is_dir():
            raise CommandError(f"Le dossier {chemin.parent} est introuvable.")

        prefixe = f"charge_{uuid4().hex[:12]}"
        mot_de_passe = get_random_string(20)
        mot_de_passe_hache = make_password(mot_de_passe)
        referent = User.objects.create_user(username=f"{prefixe}_referent")
        debut = timezone.now()
        epreuve = Epreuve.objects.create(
            nom=f"Simulation {prefixe}",
            referent=referent,
            date_debut=debut - timedelta(minutes=1),
            date_fin=debut + timedelta(hours=8),
            temps_limite=True,
            duree=45,
        )
        exercices = Exercice.objects.bulk_create(
            [
                Exercice(
                    epreuve=epreuve,
                    titre=f"Exercice {numero}",
                    numero=numero,
                    avec_jeu_de_test=True,
                    nombre_max_soumissions=200,
                )
                for numero in range(1, options["exercices"] + 1)
            ]
        )
        JeuDeTest.objects.bulk_create(
            [
                JeuDeTest(exercice=exercice, instance=str(exercice.numero), reponse="42")
                for exercice in exercices
            ]
        )
        equipes = User.objects.bulk_create(
            [
                User(username=f"{prefixe}_{numero:03d}", password=mot_de_passe_hache)
                for numero in range(1, options["equipes"] + 1)
            ]
        )
        role, _ = Group.objects.get_or_create(name="Participant")
        appartenance_role = User.groups.through
        appartenance_role.objects.bulk_create(
            [appartenance_role(user_id=equipe.pk, group_id=role.pk) for equipe in equipes]
        )
        groupe = GroupeParticipant.objects.create(nom=prefixe, referent=referent, statut="VALIDE")
        ParticipantEstDansGroupe.objects.bulk_create(
            [ParticipantEstDansGroupe(utilisateur=equipe, groupe=groupe) for equipe in equipes]
        )
        if options["initialiser_a_l_ouverture"]:
            GroupeParticipeAEpreuve.objects.create(epreuve=epreuve, groupe=groupe)
        else:
            epreuve.inscrire_groupe(groupe)

        try:
            with chemin.open("x", encoding="utf-8", newline="") as fichier:
                redacteur = csv.writer(fichier)
                redacteur.writerow(["username", "password", "epreuve"])
                redacteur.writerows(
                    (equipe.username, mot_de_passe, epreuve.hashid) for equipe in equipes
                )
        except OSError as erreur:
            raise CommandError(f"Impossible d'écrire {chemin} : {erreur}") from erreur
        self.stdout.write(
            self.style.SUCCESS(f"{len(equipes)} comptes fictifs enregistrés dans {chemin}.")
        )
