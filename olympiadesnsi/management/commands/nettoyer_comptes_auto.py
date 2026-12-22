"""Liste et, sur confirmation, supprime les comptes de groupes auto orphelins."""

from collections import defaultdict

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Exists, OuterRef

from participants.models import ParticipantEstDansGroupe


PREFIXE_GROUPE = "auto-"


def comptes_candidats():
    utilisateur = get_user_model()
    appartenances = ParticipantEstDansGroupe.objects.filter(utilisateur_id=OuterRef("pk"))

    comptes = (
        utilisateur.objects.filter(is_staff=False, is_superuser=False)
        .exclude(groups__name__iexact="Organisateur")
        .filter(
            Exists(appartenances.filter(groupe__nom__istartswith=PREFIXE_GROUPE)),
            ~Exists(appartenances.exclude(groupe__nom__istartswith=PREFIXE_GROUPE)),
            ~Exists(appartenances.filter(groupe__epreuves__isnull=False)),
        )
    )

    # Préserve aussi les comptes encore référencés directement, par exemple comme
    # participant à une épreuve, auteur d'un rendu ou référent d'un groupe.
    for modele in apps.get_models():
        if modele is ParticipantEstDansGroupe:
            continue
        for champ in modele._meta.local_fields:
            if (champ.many_to_one or champ.one_to_one) and champ.related_model is utilisateur:
                reference = modele._base_manager.filter(
                    **{champ.attname: OuterRef(champ.target_field.attname)}
                )
                comptes = comptes.filter(~Exists(reference))

    return comptes


class Command(BaseCommand):
    help = "Liste les comptes orphelins de groupes auto- et permet de les supprimer."

    def add_arguments(self, parser):
        parser.add_argument(
            "--supprimer",
            action="store_true",
            help="Supprime les comptes affichés après une confirmation interactive.",
        )

    def handle(self, *args, **options):
        comptes = list(comptes_candidats().order_by("username", "pk").values_list("pk", "username"))
        if not comptes:
            self.stdout.write("Aucun compte correspondant.")
            return

        identifiants = [identifiant for identifiant, _ in comptes]
        groupes = defaultdict(set)
        appartenances = ParticipantEstDansGroupe.objects.filter(utilisateur_id__in=identifiants)
        for identifiant, nom in appartenances.values_list("utilisateur_id", "groupe__nom"):
            groupes[identifiant].add(nom)

        for identifiant, nom_utilisateur in comptes:
            noms_groupes = ", ".join(sorted(groupes[identifiant]))
            self.stdout.write(f"{identifiant} | {nom_utilisateur} | {noms_groupes}")
        self.stdout.write(f"Comptes candidats : {len(comptes)}")

        if not options["supprimer"]:
            return

        try:
            confirmation = input("Saisir SUPPRIMER pour confirmer : ")
        except EOFError:
            raise CommandError("Confirmation interactive requise.") from None
        if confirmation.strip() != "SUPPRIMER":
            self.stdout.write("Suppression annulée.")
            return

        with transaction.atomic():
            utilisateur = get_user_model()
            list(utilisateur.objects.filter(pk__in=identifiants).order_by("pk")
                 .select_for_update().values_list("pk", flat=True))
            selection = comptes_candidats().filter(pk__in=identifiants)
            if set(selection.values_list("pk", "username")) != set(comptes):
                raise CommandError("La liste a changé. Relance la commande pour la vérifier.")
            _, suppressions = selection.delete()

        nombre = suppressions.get(utilisateur._meta.label, 0)
        self.stdout.write(self.style.SUCCESS(f"Comptes supprimés : {nombre}"))
