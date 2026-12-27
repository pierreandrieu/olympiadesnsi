import io
import logging
import zipfile
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Prefetch, QuerySet
from django.shortcuts import get_object_or_404
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseRedirect, HttpRequest, HttpResponse
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from epreuve.services.brouillons import BrouillonConcurrent, enregistrer_brouillon
from django_ratelimit.decorators import ratelimit
from django.contrib import messages
from django.urls import reverse
from epreuve.models import Epreuve, Exercice, JeuDeTest, MembreComite, UserEpreuve, UserExercice
from epreuve.forms import ExerciceForm, AjoutOrganisateurForm
from epreuve.services.enonces import nettoyer_enonce
from epreuve.services.ouverture import preparer_exercices_participant, temps_restant_a_ouverture
from epreuve.services.resultats import exporter_rendus, preparer_rendus_participants
from epreuve.services.soumissions import (
    LimiteSoumissionsAtteinte,
    SoumissionHorsDelai,
    enregistrer_soumission,
)
from participants.models import GroupeParticipant
import olympiadesnsi.decorators as decorators
import json
from typing import List, Optional, Dict, Set, Tuple, Any

from olympiadesnsi.constants import MAX_CODE_LENGTH, MAX_REPONSE_LENGTH
from olympiadesnsi.utils import encode_id

logger = logging.getLogger(__name__)


@csrf_protect
@login_required
@decorators.participant_inscrit_a_epreuve_required
@ratelimit(key='user', rate='10/m', block=True)
@ratelimit(key='user', rate='2/s', block=True)
def soumettre(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Non autorisé"}, status=405)

    mode_simple = request.POST.get("mode") == "simple"

    def erreur(message, statut):
        if mode_simple:
            return render(request, "olympiadesnsi/erreur.html", {"message": message}, status=statut)
        return JsonResponse({"success": False, "error": message}, status=statut)

    try:
        donnees = request.POST if mode_simple else json.loads(request.body)
        if not mode_simple and not isinstance(donnees, dict):
            raise ValueError
        exercice_id = donnees.get("exercice_id")
        if type(exercice_id) not in (int, str):
            raise ValueError
        exercice_id = int(exercice_id)
        code_soumis = donnees.get("code_soumis", "")
        solution_instance = donnees.get("solution_instance", "")
        revision = donnees.get("revision_brouillon")
        if revision is not None:
            if type(revision) not in (int, str) or int(revision) < 0:
                raise ValueError
            revision = int(revision)
        if exercice_id <= 0 or not isinstance(code_soumis, str) or not isinstance(solution_instance, str):
            raise ValueError
    except ValueError:
        return erreur("Données invalides", 400)

    code_soumis = code_soumis.replace("\u00A0", " ").replace("\u200B", "").replace("\t", "    ")
    if len(code_soumis) > MAX_CODE_LENGTH or len(solution_instance) > MAX_REPONSE_LENGTH:
        return render(
            request, "olympiadesnsi/erreur.html",
            {"message": "La taille des données envoyées est trop importante."}, status=413,
        )

    epreuve = request.epreuve
    try:
        resultat = enregistrer_soumission(epreuve, request.user, exercice_id, code_soumis, solution_instance, revision)
    except UserExercice.DoesNotExist:
        return erreur("Exercice introuvable", 404)
    except SoumissionHorsDelai:
        return redirect("afficher_epreuve", hash_epreuve_id=epreuve.hashid)
    except LimiteSoumissionsAtteinte:
        return erreur("Nombre maximum de soumissions atteint", 403)

    if mode_simple:
        messages.success(request, "Soumission enregistrée.")
        return redirect(reverse("afficher_epreuve", args=[epreuve.hashid]) + "?mode=simple#exercice-" + str(exercice_id))
    return JsonResponse(resultat)


@never_cache
@require_POST
@csrf_protect
@login_required
@decorators.participant_inscrit_a_epreuve_required
@ratelimit(key="user", rate="120/m", block=True)
def sauvegarder_brouillon(request, epreuve_id):
    try:
        donnees = json.loads(request.body)
        identifiant, code, revision = donnees["exercice_id"], donnees["code"], donnees["revision"]
        if (type(identifiant) is not int or not 0 < identifiant < 2**63
                or type(revision) is not int or not 0 <= revision < 2**31
                or not isinstance(code, str) or "\x00" in code):
            raise ValueError
        code.encode("utf-8")
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"success": False}, status=400)
    if len(code) > MAX_CODE_LENGTH:
        return JsonResponse({"success": False}, status=413)
    try:
        revision = enregistrer_brouillon(request.epreuve, request.user, identifiant, code, revision)
    except UserExercice.DoesNotExist:
        return JsonResponse({"success": False}, status=404)
    except (BrouillonConcurrent, SoumissionHorsDelai):
        return JsonResponse({"success": False}, status=409)
    return JsonResponse({"success": True, "revision": revision})


@login_required
@decorators.participant_inscrit_a_epreuve_required
def detail_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    epreuve: Epreuve = getattr(request, 'epreuve', None)
    indication_utilisateurs_retour: int = 0
    anonymats: List[str] = ["", "", ""]  # Valeurs par défaut
    user_epreuve: Optional[UserEpreuve] = None

    if epreuve:
        exercices: QuerySet[Exercice] = epreuve.get_exercices()
        for exercice in exercices:
            if exercice.avec_jeu_de_test and exercice.retour_en_direct:
                indication_utilisateurs_retour += 1

        # Récupération ou création de l'entrée `UserEpreuve`
        user_epreuve, _ = UserEpreuve.objects.get_or_create(participant=request.user, epreuve=epreuve)
        anonymats = user_epreuve.get_anonymat()

    if request.method == "POST":
        # Récupération des choix de l'utilisateur
        anonymats = []
        for i in range(1, 4):
            choix = request.POST.get(f"choix_{i}")
            if choix == "1":  # Numéro d'anonymat fourni
                anonymat = request.POST.get(f"anonymat_{i}", "").strip()
                anonymats.append(anonymat if anonymat else "?")
            elif choix == "2":  # Pas de numéro mais a participé
                anonymats.append("?")
            elif choix == "3":  # N'a pas participé
                anonymats.append("-")
            else:
                anonymats.append(";")

        # Sauvegarde en base de données
        if user_epreuve:
            user_epreuve.set_anonymat(anonymats)

        return redirect('afficher_epreuve', hash_epreuve_id=encode_id(epreuve.id))
    return render(request, "epreuve/detail_epreuve.html", {
        "epreuve": epreuve,
        "indication_utilisateurs_retour": indication_utilisateurs_retour,
        "anonymats": anonymats
    })


@never_cache
@login_required
@decorators.participant_inscrit_a_epreuve_required
def afficher_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    epreuve = request.epreuve
    if epreuve.pas_commencee():
        return render(request, "epreuve/erreurs/epreuve_pas_encore_ouverte.html")

    if epreuve.est_close():
        return render(request, "epreuve/erreurs/epreuve_terminee.html")

    temps_restant = temps_restant_a_ouverture(epreuve, request.user)
    if temps_restant is not None and temps_restant < 1:
        return render(request, "epreuve/erreurs/temps_ecoule.html")

    exercices = preparer_exercices_participant(epreuve, request.user)
    modele = "epreuve/afficher_simple.html" if request.GET.get("mode") == "simple" else "epreuve/afficher_epreuve.html"
    return render(request, modele, {
        "epreuve": epreuve,
        "url_brouillon": reverse("sauvegarder_brouillon", args=[epreuve.hashid]),
        "exercices_json": json.dumps(exercices),
        "exercices_donnees": exercices,
        "temps_restant": temps_restant,
        "url": reverse("soumettre", kwargs={"hash_epreuve_id": encode_id(epreuve.id)}),
        "template_base": "olympiadesnsi/base_participant.html",
    })


@login_required
@decorators.administrateur_epreuve_required
def supprimer_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    epreuve: Epreuve = getattr(request, 'epreuve', None)
    if request.method == "POST":
        epreuve.delete()
        return redirect('espace_organisateur')
    return redirect('espace_organisateur')


@login_required
@decorators.membre_comite_required
def visualiser_epreuve_organisateur(request, epreuve_id: int):
    epreuve: Epreuve = getattr(request, 'epreuve', None)
    # Calcul du temps restant pour compléter l'épreuve, si applicable.
    temps_restant_secondes: Optional[int] = None
    if epreuve and epreuve.temps_limite:
        temps_restant_secondes = epreuve.duree * 60

    # Sélection de tous les exercices associés à l'épreuve, ordonnés par leur numéro.
    exercices: List[Exercice] = list(Exercice.objects.filter(epreuve=epreuve).order_by('numero'))

    exercices_json_list: List[Dict[str, object]] = []
    for ex in exercices:
        jeu_de_test: Optional[JeuDeTest] = None
        if ex.avec_jeu_de_test:
            jeu_de_test = ex.pick_jeu_de_test()

        exercice_dict: Dict[str, object] = {
            'id': ex.id,
            'titre': ex.titre,
            'bareme': ex.bareme,
            'enonce': nettoyer_enonce(ex.enonce),
            'enonce_code': ex.enonce_code,
            'type_exercice': ex.type_exercice,
            'avec_jeu_de_test': ex.avec_jeu_de_test,
            'reponse_jeu_de_test_enregistree': "reponse_eleve",
            'code_enregistre': "code_eleve",
            'code_a_soumettre': ex.code_a_soumettre,
            'nb_soumissions_restantes': ex.nombre_max_soumissions,
            'nb_max_soumissions': ex.nombre_max_soumissions,
            'retour_en_direct': ex.retour_en_direct,
            'instance_de_test': jeu_de_test.instance if jeu_de_test else "",
            'reponse_valide': False,
            'reponse_attendue': jeu_de_test.reponse if jeu_de_test else "",
        }

        exercices_json_list.append(exercice_dict)

    # Conversion des données des exercices en JSON pour utilisation côté client.
    exercices_json: str = json.dumps(exercices_json_list)
    return render(request, 'epreuve/afficher_epreuve.html', {
        'epreuve': epreuve,
        'exercices_json': exercices_json,
        'exercices_donnees': exercices_json_list,
        'temps_restant': temps_restant_secondes,
        "lecture_seule": True,
        "template_base": "olympiadesnsi/base_organisateur.html",
    })


@login_required
@decorators.administrateur_epreuve_required
def ajouter_organisateur(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    """
    Vue pour ajouter un organisateur au comité d'organisation d'une épreuve.

    Cette vue permet à un administrateur d'épreuve d'ajouter un nouvel utilisateur
    au comité de l'épreuve spécifiée, si cet utilisateur :
      - existe,
      - n’est pas déjà dans le comité,
      - n’est pas le référent de l’épreuve.

    L'objet `epreuve` est injecté dynamiquement dans `request` par le décorateur
    `@administrateur_epreuve_required`.

    Args:
        request (HttpRequest): Requête HTTP reçue.
        epreuve_id (int): Identifiant de l'épreuve concernée (non utilisé ici car injecté par décorateur).

    Returns:
        HttpResponse: Redirection en cas de succès, ou rendu du template avec erreurs sinon.
    """
    # L'objet épreuve est garanti par le décorateur, on l’extrait via `getattr`
    epreuve: Epreuve = getattr(request, 'epreuve')

    # Initialisation du formulaire (lié ou non à POST)
    form: AjoutOrganisateurForm = AjoutOrganisateurForm(
        data=request.POST or None,
        epreuve=epreuve,
        request_user=request.user
    )

    if request.method == "POST" and form.is_valid():
        # Récupération du nom d'utilisateur validé (garanti existant et admissible)
        username: str = form.cleaned_data['username']
        user_to_add: User = User.objects.get(username=username)

        # Ajout au comité
        MembreComite.objects.create(epreuve=epreuve, membre=user_to_add)

        # Message de confirmation
        messages.success(
            request,
            f"{username} a bien été ajouté au comité d'organisation de l'épreuve « {epreuve.nom} »."
        )

        # Redirection vers la page d’espace organisateur
        return HttpResponseRedirect(reverse('espace_organisateur'))
    if not form.is_valid():
        username_errors = form.errors.get('username')
        if username_errors:
            messages.error(request, username_errors[0])
    return redirect('espace_organisateur')


@login_required
@decorators.administrateur_epreuve_required
def retirer_organisateur(request: HttpRequest, epreuve_id: int, user_id: int) -> HttpResponse:
    """
    Supprime un membre du comité d'organisation d'une épreuve.

    Cette action est strictement réservée au référent de l'épreuve. Le référent
    ne peut pas se retirer lui-même via cette vue.

    Args:
        request (HttpRequest): L'objet de la requête HTTP.
        epreuve_id (int): L'identifiant entier de l'épreuve (décodé depuis le hash).
        user_id (int): L'identifiant du membre à retirer.

    Returns:
        HttpResponse: Une redirection vers l'espace organisateur avec un message.
    """
    # Récupère l'objet Epreuve depuis le décorateur
    epreuve: Epreuve = getattr(request, 'epreuve', None)  # Épreuve récupérée par le décorateur.

    # Récupère l'utilisateur à supprimer
    utilisateur: User = get_object_or_404(User, id=user_id)

    # Interdit de retirer le référent lui-même
    if utilisateur == epreuve.referent:
        messages.error(request, "Le référent ne peut pas se retirer lui-même.")
        return redirect("espace_organisateur")

    # Vérifie s'il est bien membre du comité
    membre = MembreComite.objects.filter(epreuve=epreuve, membre=utilisateur).first()
    if membre:
        membre.delete()
        messages.success(request, f"{utilisateur.username} a été retiré du comité d'organisation.")
    else:
        messages.warning(request, f"{utilisateur.username} ne fait pas partie du comité.")

    return redirect("espace_organisateur")


@login_required
@decorators.membre_comite_required
def inscrire_groupes_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    """
    Inscrit des groupes de participants à une épreuve donnée, en vérifiant que l'utilisateur est un administrateur
    de l'épreuve. Cette vue permet de sélectionner plusieurs groupes pour les inscrire à une épreuve spécifique.

    Args:
        request (HttpRequest): L'objet requête HTTP.
        epreuve_id (int): L'ID de l'épreuve à laquelle les groupes seront inscrits.

    Returns:
        HttpResponse: L'objet réponse HTTP pour rediriger ou afficher la page.
    """
    epreuve: Epreuve = getattr(request, 'epreuve', None)  # Épreuve récupérée par le décorateur.
    logger.debug("epreuve pour inscription : ", epreuve)

    if request.method == 'POST':
        # IDs des groupes sélectionnés pour l'inscription.
        groupe_ids: List[str] = request.POST.getlist(key='groups', default=[])
        logger.debug("id des groupes a inscrire : ", groupe_ids)
        with transaction.atomic():
            for groupe_id in groupe_ids:
                groupe: GroupeParticipant = get_object_or_404(GroupeParticipant, id=groupe_id)
                epreuve.inscrire_groupe(groupe)
                if epreuve.annale:
                    epreuve.annale.inscrire_groupe(groupe)

            messages.success(request, "Les groupes et leurs membres ont été inscrits avec succès à l'épreuve.")
            return redirect('espace_organisateur')
    groupes_non_inscrits = epreuve.groupes_disponibles_pour_inscription(request.user)

    return render(request, 'epreuve/inscrire_groupes_epreuve.html',
                  {'epreuve': epreuve, 'groupes': groupes_non_inscrits})


@login_required
@decorators.membre_comite_required
@decorators.resolve_hashid_param("groupe_hashid", target_name="groupe_id")
def desinscrire_groupe_epreuve(request: HttpRequest, epreuve_id: int, groupe_id: int) -> HttpResponse:
    """
    Supprime l’inscription d’un groupe à une épreuve, en retirant tous les liens associés.

    Cette opération :
    - supprime le lien entre le groupe et l’épreuve (`GroupeParticipeAEpreuve`) ;
    - supprime tous les exercices liés à cette épreuve pour chaque membre du groupe (`UserExercice`) ;
    - supprime également les liens entre chaque membre et l’épreuve (`UserEpreuve`) ;
    - met à jour le cache du nombre de participants.

    Elle est effectuée de manière atomique pour garantir l'intégrité des données.

    Args:
        request (HttpRequest): La requête HTTP Django.
        epreuve_id (int): Identifiant de l’épreuve concernée.
        groupe_id (int): Identifiant du groupe à désinscrire.

    Returns:
        HttpResponse: Redirection vers l’espace organisateur avec un message de confirmation.
    """

    # Récupère l’épreuve depuis la base de données (ou 404 si non trouvée)
    epreuve: Epreuve = get_object_or_404(Epreuve, pk=epreuve_id)

    # Récupère le groupe concerné (ou 404 si non trouvé)
    groupe: GroupeParticipant = get_object_or_404(GroupeParticipant, pk=groupe_id)

    # L’ensemble de la désinscription est encapsulé dans une transaction unique
    with transaction.atomic():
        epreuve.desinscrire_groupe(groupe)

    # Message de confirmation à l’utilisateur
    messages.success(
        request,
        f"Les membres du groupe {groupe.nom} ont été désinscrits de l'épreuve {epreuve.nom}."
    )

    # Redirige vers l’espace organisateur
    return redirect('espace_organisateur')


@login_required
@decorators.resolve_hashid_param("hash_exercice_id", target_name="id_exercice")
@decorators.membre_comite_required
def supprimer_exercice(request: HttpRequest, epreuve_id: int, id_exercice: int) -> HttpResponse:
    """
    Supprime un exercice spécifique et affiche un message de succès.

    Cette vue est accessible uniquement aux utilisateurs qui ont les droits nécessaires sur
    l'exercice, vérifiés par le décorateur 'administrateur_exercice_required'. L'exercice à supprimer
    est identifié par son ID et est récupéré automatiquement par le décorateur.

    Args:
        request (HttpRequest): L'objet HttpRequest.
        id_exercice (int): L'identifiant de l'exercice à supprimer.

    Returns:
        HttpResponse: Redirige vers l'espace organisateur après la suppression de l'exercice.
    """
    # L'objet exercice est récupéré par le décorateur 'administrateur_exercice_required'
    exercice: Exercice = getattr(request, 'exercice', None)

    # Sauvegarde le titre et le nom de l'épreuve avant la suppression pour l'utiliser dans le message
    titre_exercice: str = exercice.titre
    nom_epreuve: str = exercice.epreuve.nom

    # Procède à la suppression de l'exercice
    exercice.delete()

    # Affiche un message de succès incluant le titre de l'exercice et le nom de l'épreuve
    messages.success(request, f"L'exercice '{titre_exercice}' de l'épreuve '{nom_epreuve}' a été supprimé.")

    # Redirige vers l'espace organisateur après la suppression
    return redirect('espace_organisateur')


@login_required
@decorators.resolve_hashid_param("hash_exercice_id", target_name="id_exercice")
@decorators.membre_comite_required
def supprimer_jeux_de_test(request: HttpRequest, epreuve_id: int, id_exercice: int) -> HttpResponse:
    """
    Supprime tous les jeux de test associés à un exercice spécifique.

    Cette vue est protégée par deux décorateurs qui garantissent que l'utilisateur est connecté
    et qu'il a les droits d'administrateur sur l'exercice concerné (soit en étant le référent
    de l'épreuve associée, soit l'auteur de l'exercice).

    Args:
        request (HttpRequest): L'objet HttpRequest.
        id_exercice (int): L'identifiant de l'exercice dont les jeux de test doivent être supprimés.

    Returns:
        HttpResponse: Redirige vers la vue d'édition de l'exercice après la suppression des jeux de test.
    """

    # Récupère tous les jeux de test associés à l'exercice spécifié par son ID
    jdts = JeuDeTest.objects.filter(exercice_id=id_exercice)

    # Parcourt chaque jeu de test et le supprime
    for jdt in jdts:
        jdt.delete()

    # Après la suppression, redirige vers la vue d'édition de l'exercice pour refléter les changements
    return redirect('editer_exercice',
                    hash_epreuve_id=encode_id(epreuve_id),
                    exercice_hashid=encode_id(id_exercice))


@login_required
@decorators.membre_comite_required
def creer_exercice(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    return _creer_ou_editer_exercice(request, request.epreuve)


@login_required
@decorators.membre_comite_required
@decorators.resolve_hashid_param("exercice_hashid", target_name="id_exercice")
def editer_exercice(request: HttpRequest, epreuve_id: int, id_exercice: int) -> HttpResponse:
    exercice: Exercice = get_object_or_404(Exercice, id=id_exercice)
    return _creer_ou_editer_exercice(request, request.epreuve, exercice)


def _creer_ou_editer_exercice(
        request: HttpRequest,
        epreuve: Epreuve,
        exercice: Optional[Exercice] = None
) -> HttpResponse:
    """
    Vue pour créer ou éditer un exercice dans une épreuve.

    Si un exercice est fourni, on est en mode édition. Sinon, on crée un nouvel exercice.

    Args:
        request (HttpRequest): L'objet requête.
        epreuve (Epreuve): L'épreuve concernée.
        exercice (Optional[Exercice]): L'exercice à éditer, ou None si création.

    Returns:
        HttpResponse: La page de formulaire.
    """

    jeux_de_test_str, resultats_jeux_de_test_str = "", ""
    jdt_anciens: Set[Tuple[str, str]] = set()
    jeux_de_test = JeuDeTest.objects.none()

    if exercice and exercice.avec_jeu_de_test:
        jeux_de_test = JeuDeTest.objects.filter(exercice=exercice)
        jeux_de_test_str = exercice.separateur_jeu_test_effectif.join(jeu.instance for jeu in jeux_de_test)
        resultats_jeux_de_test_str = exercice.separateur_reponse_jeudetest_effectif.join(
            jeu.reponse for jeu in jeux_de_test)

    if request.method == 'POST':
        post_data = request.POST.copy()
        # Normalisation des séparateurs
        post_data['separateur_jeux_de_test'] = post_data.get('separateur_jeux_de_test', '').replace('\\n', '\n')
        post_data['separateur_resultats_jeux_de_test'] = post_data.get('separateur_resultats_jeux_de_test', '').replace(
            '\\n', '\n')

        form = ExerciceForm(post_data, instance=exercice, initial={
            'jeux_de_test': jeux_de_test_str,
            'resultats_jeux_de_test': resultats_jeux_de_test_str,
            'separateur_jeux_de_test': post_data['separateur_jeux_de_test'],
            'separateur_resultats_jeux_de_test': post_data['separateur_resultats_jeux_de_test'],
        })

        if form.is_valid():
            exercice = form.save(commit=False)
            exercice.epreuve = epreuve
            action = "mis à jour"

            if not exercice.pk:  # cas création
                exercice.auteur = request.user
                action = "créé"
            exercice.separateur_jeu_test = post_data['separateur_jeux_de_test'] or '\n'
            exercice.separateur_reponse_jeudetest = post_data['separateur_resultats_jeux_de_test'] or '\n'
            exercice.save()
            if action == "créé":
                exercice.inscrire_utilisateurs_de_epreuve()

            # Traitement des jeux de test si activés
            if form.cleaned_data.get('avec_jeu_de_test'):
                nouveaux_jdt: Set[Tuple[str, str]] = set()
                jeux = form.cleaned_data.get('jeux_de_test', '').split(exercice.separateur_jeu_test_effectif)
                resultats = form.cleaned_data.get('resultats_jeux_de_test', '').split(
                    exercice.separateur_reponse_jeudetest_effectif)

                for jeu in jeux_de_test:
                    jdt_anciens.add((jeu.instance, jeu.reponse))

                for jeu, res in zip(jeux, resultats):
                    jeu_tuple = (jeu.strip(), res.strip())
                    if all(jeu_tuple) and jeu_tuple not in jdt_anciens:
                        JeuDeTest.objects.create(exercice=exercice, instance=jeu_tuple[0], reponse=jeu_tuple[1])
                    nouveaux_jdt.add(jeu_tuple)

                for jeu in jeux_de_test:
                    if (jeu.instance.strip(), jeu.reponse.strip()) not in nouveaux_jdt:
                        jeu.delete()
            else:
                exercice.vider_jeux_de_test()
            exercice.assigner_jeux_de_test()
            messages.success(request,
                             f"L'exercice {exercice.titre} a été {action} avec succès pour l'épreuve {epreuve.nom}.")
            return redirect('espace_organisateur')

    else:
        form = ExerciceForm(instance=exercice, initial={
            'jeux_de_test': jeux_de_test_str,
            'resultats_jeux_de_test': resultats_jeux_de_test_str,
            'separateur_jeux_de_test': exercice.separateur_jeu_test_effectif.replace("\n",
                                                                                     "\\n") if exercice else "\\n",
            'separateur_resultats_jeux_de_test': exercice.separateur_reponse_jeudetest_effectif.replace("\n",
                                                                                                        "\\n") if exercice else "\\n",
        })

    champs_invisibles = ['jeux_de_test', 'resultats_jeux_de_test', 'retour_en_direct']
    champs_visibles = [field.name for field in form.visible_fields() if field.name not in champs_invisibles]

    return render(request, 'epreuve/creer_exercice.html', {
        'form': form,
        'champs_visibles': champs_visibles,
        'champs_invisibles': champs_invisibles,
        'epreuve': epreuve,
        'exercice_id': exercice.id if exercice else None,
        'jeux_de_test': jeux_de_test_str,
        'resultats_jeux_de_test': resultats_jeux_de_test_str,
        'separateur_jeux_de_test': form.initial['separateur_jeux_de_test'],
        'separateur_resultats_jeux_de_test': form.initial['separateur_resultats_jeux_de_test'],
    })


@login_required
@decorators.membre_comite_required
def rendus_participants(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    contexte = preparer_rendus_participants(request.epreuve)
    return render(request, "epreuve/rendus_participants.html", contexte)


@login_required
@decorators.membre_comite_required
def export_data(request: HttpRequest, epreuve_id: int, by: str) -> HttpResponse:
    epreuve = request.epreuve
    archive = exporter_rendus(epreuve, by)
    reponse = HttpResponse(archive, content_type="application/zip")
    reponse["Content-Disposition"] = f"attachment; filename={epreuve.nom[:30]}_{by}_data_export_{epreuve_id}.zip"
    return reponse


@login_required
@decorators.membre_comite_required
@transaction.atomic
def copier_epreuve(request: HttpRequest, epreuve_id: int):
    """
    Vue pour copier une épreuve.
    L'épreuve créée est identique à l'épreuve dont l'id est en paramètre, 
    sauf le référent qui est l'utilisateur à l'origine de la copie, et le nom
    qui commence par "copie de".
    Les exercices associés à l'épreuve sont également copiés.
    Les jeux de données associés aux exercices sont également copiés, dans la limite
     de 5 par exercice.  
    
    Args:
        request (HttpRequest): L'objet requête HTTP.
        epreuve_id (int): L'identifiant de l'épreuve à copier

    Returns:
        HttpResponse: La réponse HTTP rendue.
    """
    epreuve_originale: Epreuve = request.epreuve

    nom_unique: str = Epreuve.generer_nom_copie(epreuve_originale.nom, epreuve_originale.referent)
    # Création de la copie
    nouvelle_epreuve: Epreuve = Epreuve(
        nom=nom_unique,
        date_debut=epreuve_originale.date_debut,
        date_fin=epreuve_originale.date_fin,
        duree=epreuve_originale.duree,
        referent=epreuve_originale.referent,
        exercices_un_par_un=epreuve_originale.exercices_un_par_un,
        temps_limite=epreuve_originale.temps_limite,
        inscription_externe=False,  # forcé à False
    )
    nouvelle_epreuve.save()  # génère l'ID et le code automatiquement via save()

    # Ajout de request.user au comité de la nouvelle épreuve
    MembreComite.objects.create(epreuve=nouvelle_epreuve, membre=request.user)
    cinq_jeux_de_test: Optional[QuerySet[JeuDeTest]] = None
    for exercice in epreuve_originale.get_exercices():
        if exercice.avec_jeu_de_test:
            cinq_jeux_de_test = exercice.get_jeux_de_test()[:5]
        exercice.pk = None  # on crée un nouvel objet
        exercice.epreuve = nouvelle_epreuve
        exercice.auteur = request.user
        exercice.save()

        # Copie jusqu’à 5 jeux de tests_epreuve, s’il y en a
        if exercice.avec_jeu_de_test:
            for jeu in cinq_jeux_de_test:
                # Création d’un nouveau jeu de test lié à l’exercice copié
                JeuDeTest.objects.create(
                    exercice=exercice,  # le nouvel exercice
                    instance=jeu.instance,
                    reponse=jeu.reponse
                )

    messages.success(request, f"L'épreuve a été copiée avec succès.")
    return redirect('espace_organisateur')


@login_required
@decorators.membre_comite_required
def exporter_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    """
    Exporte une épreuve au format JSON dans une archive ZIP contenant :
    - une version complète avec tous les jeux de test,
    - une version allégée avec seulement les 5 premiers jeux de test par exercice.

    Cette vue utilise une stratégie optimisée pour réduire les requêtes à la base de données,
    en préchargeant tous les exercices et leurs jeux de test associés.

    Args:
        request (HttpRequest): La requête HTTP envoyée par l'utilisateur.
        epreuve_id (int): Identifiant de l'épreuve à exporter.

    Returns:
        HttpResponse: Une réponse contenant une archive ZIP prête à être téléchargée.
    """

    # Récupération de l'épreuve ou 404 si elle n'existe pas
    epreuve: Epreuve = request.epreuve
    epreuve_id: int = epreuve.id

    # Préchargement de tous les exercices et jeux de test associés
    exercices_qs: List[Exercice] = (
        Epreuve.objects
        .prefetch_related(
            Prefetch("exercices", queryset=Exercice.objects.prefetch_related("jeux_de_test"))
        )
        .get(id=epreuve.id)
        .exercices.all()  # .exercices grâce au related_name
    )

    def construire_dictionnaire_export(max_tests: Optional[int] = None) -> Dict[str, Any]:
        """
        Construit un dictionnaire représentant l'épreuve et ses exercices,
        avec une option pour limiter le nombre de jeux de test.

        Args:
            max_tests (Optional[int]): Nombre maximal de jeux de test par exercice.
                Si None, inclut tous les jeux.

        Returns:
            Dict[str, Any]: Dictionnaire structuré pour export JSON.
        """
        dictionnaire_epreuve: Dict[str, Any] = {
            "nom": epreuve.nom,
            "date_debut": epreuve.date_debut.isoformat(),
            "date_fin": epreuve.date_fin.isoformat(),
            "duree": epreuve.duree,
            "exercices_un_par_un": epreuve.exercices_un_par_un,
            "temps_limite": epreuve.temps_limite,
            "exercices": []
        }

        for exercice in exercices_qs:
            dictionnaire_exercice: Dict[str, Any] = {
                "titre": exercice.titre,
                "auteur_username": exercice.auteur.username if exercice.auteur else None,
                "bareme": exercice.bareme,
                "type_exercice": exercice.type_exercice,
                "enonce": exercice.enonce,
                "enonce_code": exercice.enonce_code,
                "avec_jeu_de_test": exercice.avec_jeu_de_test,
                "separateur_jeu_test": exercice.separateur_jeu_test,
                "separateur_reponse_jeudetest": exercice.separateur_reponse_jeudetest,
                "retour_en_direct": exercice.retour_en_direct,
                "code_a_soumettre": exercice.code_a_soumettre,
                "nombre_max_soumissions": exercice.nombre_max_soumissions,
                "jeux_de_test": []
            }

            if exercice.avec_jeu_de_test:
                jeux_de_test: List[JeuDeTest] = list(exercice.get_jeux_de_test())
                if max_tests is not None:
                    jeux_de_test = jeux_de_test[:max_tests]
                dictionnaire_exercice["jeux_de_test"] = [
                    {"instance": jeu.instance, "reponse": jeu.reponse}
                    for jeu in jeux_de_test
                ]

            dictionnaire_epreuve["exercices"].append(dictionnaire_exercice)

        return dictionnaire_epreuve

    # Génération des deux versions JSON
    nom_slugifie: str = slugify(epreuve.nom)
    json_complet: str = json.dumps(construire_dictionnaire_export(), ensure_ascii=False, indent=2)
    json_light: str = json.dumps(construire_dictionnaire_export(max_tests=5), ensure_ascii=False, indent=2)

    # Création de l’archive ZIP en mémoire
    buffer_zip: io.BytesIO = io.BytesIO()
    with zipfile.ZipFile(buffer_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{nom_slugifie}_complete.json", json_complet)
        archive.writestr(f"{nom_slugifie}_light.json", json_light)

    # Préparation de la réponse HTTP
    buffer_zip.seek(0)
    response: HttpResponse = HttpResponse(buffer_zip, content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="epreuve_{nom_slugifie}.zip"'
    return response
