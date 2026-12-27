"""Tableau de bord : suivi des équipes autorisées, sans exposer leurs rendus."""
from collections import Counter
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from epreuve.models import Exercice, UserEpreuve, UserExercice
from epreuve.utils import est_valide_reponse_jeu_de_test
from inscription.services.olympiades import groupes_portail, lister_comptes_resetables
from inscription.models import InscriptionOlympiadesGroupe
from login.activation import code_activation_equipe
from login.models import PremiereConnexionEquipe
from participants.models import ParticipantEstDansGroupe


def preparer_suivi(epreuve_source, email_enseignant):
    comptes = lister_comptes_resetables(
        epreuve_source=epreuve_source, email_enseignant=email_enseignant,
    )
    groupes_pratiques, groupes_annales = groupes_portail(
        epreuve_source=epreuve_source, email_enseignant=email_enseignant,
    )
    ids = comptes.ids_autorises
    premieres = dict(PremiereConnexionEquipe.objects.filter(equipe_id__in=ids)
                     .values_list("equipe_id", "date"))
    instant = timezone.now()

    def ligne_compte(equipe):
        return {
            "id": equipe.pk, "username": equipe.username,
            "premiere_connexion": premieres.get(equipe.pk),
            "derniere_connexion": equipe.last_login,
            "code_activation": code_activation_equipe(equipe),
        }

    # Une seule requête par lot pour les noms de groupes, participations et rendus.
    noms_groupes = {}
    for numero, etablissement, equipe_id in InscriptionOlympiadesGroupe.objects.filter(
        inscription__epreuve=epreuve_source, inscription__email_enseignant=email_enseignant,
        type_groupe=InscriptionOlympiadesGroupe.TYPE_OLYMPIADES,
        groupe__membres__utilisateur_id__in=ids,
    ).order_by("inscription__etablissement__nom", "numero").values_list(
        "numero", "inscription__etablissement__nom", "groupe__membres__utilisateur_id",
    ):
        noms_groupes.setdefault(equipe_id, []).append(f"{etablissement} · Groupe {numero}")

    def bloc(epreuve, equipes):
        ids_equipes = [equipe.pk for equipe in equipes]
        participations = dict(UserEpreuve.objects.filter(
            epreuve=epreuve, participant_id__in=ids_equipes,
        ).values_list("participant_id", "debut_epreuve"))
        rendus = UserExercice.objects.filter(
            exercice__epreuve=epreuve, participant_id__in=ids_equipes, nb_soumissions__gt=0,
        )
        traites = dict(rendus.values("participant_id").annotate(
            total=Count("pk"),
        ).values_list("participant_id", "total"))
        # Ne diffuse que les indicateurs déjà visibles par les équipes.
        # Un jeu de test réussi ne constitue pas une correction du programme.
        tests_visibles = Exercice.objects.filter(
            epreuve=epreuve, avec_jeu_de_test=True, retour_en_direct=True,
        )
        nb_tests_visibles = tests_visibles.count()
        tests_passes = Counter()
        if nb_tests_visibles:
            for equipe_id, solution, attendu in rendus.filter(
                exercice__in=tests_visibles, jeu_de_test__isnull=False,
            ).values_list("participant_id", "solution_instance_participant", "jeu_de_test__reponse").iterator():
                if solution is not None and attendu is not None and est_valide_reponse_jeu_de_test(solution, attendu):
                    tests_passes[equipe_id] += 1
        total = Exercice.objects.filter(epreuve=epreuve).count()
        lignes = []
        for equipe in equipes:
            debut = participations.get(equipe.pk)
            fin = None
            if debut:
                fin = epreuve.date_fin
                if epreuve.temps_limite and epreuve.duree is not None:
                    fin = min(fin, debut + timedelta(minutes=epreuve.duree))
            lignes.append({
                **ligne_compte(equipe),
                "groupes": ", ".join(noms_groupes.get(equipe.pk, [])),
                "debut": debut, "fin": fin,
                "etat": ("Terminée" if instant >= fin else "En cours") if fin else ("Début inconnu" if traites.get(equipe.pk, 0) else "Non commencée"),
                "traites": traites.get(equipe.pk, 0), "total": total,
                "tests_passes": tests_passes[equipe.pk],
            })
        return {"epreuve": epreuve, "lignes": lignes, "nb_tests_visibles": nb_tests_visibles}

    pratique = bloc(epreuve_source, comptes.users_olympiades)
    annales = []
    # Les droits s'appuient sur le groupe d'annales du professeur, pas sur les
    # autres inscriptions éventuelles de ce compte.
    for annale in epreuve_source.lister_annales():
        autorises = set(ParticipantEstDansGroupe.objects.filter(
            groupe__in=groupes_annales, groupe__epreuves=annale,
            utilisateur_id__in=ids,
        ).values_list("utilisateur_id", flat=True))
        equipes = [equipe for equipe in comptes.users_annales if equipe.pk in autorises]
        if equipes:
            annales.append(bloc(annale, equipes))
    return {
        "pratique": pratique, "annales_suivi": annales,
        "comptes_annales": [ligne_compte(equipe) for equipe in comptes.users_annales],
        "nb_equipes": len(pratique["lignes"]),
        "nb_demarre": sum(ligne["debut"] is not None for ligne in pratique["lignes"]),
        "nb_termine": sum(ligne["etat"] == "Terminée" for ligne in pratique["lignes"]),
    }
