import json
import logging
from typing import Optional

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import Group, User
from django.db import IntegrityError
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

import olympiadesnsi.constants as constantes
from epreuve.forms import EpreuveForm
from epreuve.models import Epreuve
from epreuve.services.edition import enregistrer_formulaire_epreuve
from epreuve.services.importation import importer_epreuve
from inscription.services.courriels import envoyer_identifiants
from inscription.services.export import exporter_inscriptions
from participants.models import GroupeParticipant
from olympiadesnsi import decorators

from participants.services import groupes as services_groupes

from .services.epreuves import classer_epreuves_participant


logger = logging.getLogger(__name__)


@login_required
@decorators.participant_required
def espace_participant(request: HttpRequest) -> HttpResponse:
    contexte = classer_epreuves_participant(request.user)
    return render(request, "intranet/espace_participant.html", contexte)


@login_required
@decorators.participant_required
def gestion_compte_participant(request: HttpRequest) -> HttpResponse:
    return render(request, 'intranet/gestion_compte_participant.html')


@login_required
@decorators.organisateur_required
def gestion_compte_organisateur(request: HttpRequest) -> HttpResponse:
    return render(request, 'intranet/gestion_compte_organisateur.html')


@login_required
@decorators.organisateur_required
def creer_groupe(request: HttpRequest) -> HttpResponse:
    """
    Vue pour créer un nouveau groupe de participants.

    Args:
        request (HttpRequest): L'objet requête HTTP.

    Returns:
        HttpResponse: La réponse HTTP.
    """
    if request.method == 'POST':
        # Récupération et validation du nom du groupe
        nom_groupe: str = request.POST.get('nom_groupe').strip()
        if not nom_groupe:
            messages.error(request, "Le nom du groupe ne peut pas être vide.")
            return redirect('creer_groupe')

        # Validation du nombre de participants
        entree_utilisateur_nb_users: str = request.POST.get('nombre_utilisateurs').strip()
        if not entree_utilisateur_nb_users.isdigit():
            messages.error(request, "Le champ 'nombre de participants' doit être entier")
            return redirect('creer_groupe')

        nombre_utilisateurs: int = int(entree_utilisateur_nb_users)
        if not 0 < nombre_utilisateurs <= constantes.MAX_USERS_PAR_GROUPE:
            messages.error(request, f'Le nombre de participants doit être entre 1 et '
                                    f'{constantes.MAX_USERS_PAR_GROUPE}.')
            return redirect('creer_groupe')

        try:
            identifiants = services_groupes.creer_groupe(request.user, nom_groupe, nombre_utilisateurs)
        except (IntegrityError, Group.DoesNotExist):
            logger.exception("Impossible de créer les comptes du nouveau groupe.")
            messages.error(request, "La création du groupe a échoué. Les comptes n’ont pas été créés.")
            return redirect('creer_groupe')
        if identifiants is None:
            messages.error(request, f'Vous avez déjà un groupe nommé {nom_groupe}.')
            return redirect('creer_groupe')

        # Préparation du fichier CSV pour téléchargement
        lignes_csv = ["Utilisateurs"] + [f"{username}" for username in identifiants]
        request.session['csv_data'] = "\n".join(lignes_csv)
        request.session['nom_groupe'] = nom_groupe

        return redirect('afficher_page_telechargement')

    # Affichage du formulaire si pas POST ou en cas d'erreur
    return render(request, 'intranet/creer_groupe.html')


@login_required
@decorators.administrateur_groupe_required
def supprimer_groupe(request: HttpRequest, groupe_id: int) -> HttpResponse:
    """
    Supprime un groupe spécifié par son ID et les utilisateurs uniquement liés à ce groupe.

    Args:
        request (HttpRequest): La requête HTTP.
        groupe_id (int): L'ID du groupe à supprimer.

    Returns:
        HttpResponse: Redirection vers l'espace organisateur après traitement.
    """
    # Récupère le groupe spécifié par l'ID.

    if request.method == "POST":
        # L'objet groupe est récupéré par le décorateur administrateur_groupe_required
        groupe: GroupeParticipant = getattr(request, 'groupe', None)

        services_groupes.supprimer_groupe_et_comptes_exclusifs(groupe)
        messages.success(request, "Groupe supprimé avec succès.")
        return redirect('espace_organisateur')

    messages.error(request, "Méthode non supportée pour cette action.")
    return redirect('espace_organisateur')


@login_required
@decorators.administrateur_groupe_required
@require_http_methods(["POST"])
def telecharger_csv(request: HttpRequest) -> HttpResponse:
    groupe_id = request.POST.get('groupe_id')

    if groupe_id is None:
        return HttpResponseForbidden("Groupe non spécifié.")

    groupe = get_object_or_404(GroupeParticipant.pour_referent(request.user), pk=groupe_id)
    identifiants = list(groupe.identifiants_participants())
    if not identifiants:
        return redirect('espace_organisateur')

    nom_fichier = f'participants_{groupe.nom}.csv'
    contenu = services_groupes.csv_identifiants(identifiants, "Username")
    response = HttpResponse(contenu, content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
    return response


@login_required
@decorators.organisateur_required
def afficher_page_telechargement(request: HttpRequest) -> HttpResponse:
    nom_groupe: str = request.session.get('nom_groupe')

    if not nom_groupe:
        return redirect('espace_organisateur')

    groupe: GroupeParticipant = get_object_or_404(GroupeParticipant.pour_referent(request.user), nom=nom_groupe)

    return render(request, 'intranet/telecharge_csv_users.html', {
        'groupe': groupe
    })


@login_required
@decorators.organisateur_required
def creer_epreuve(request: HttpRequest) -> HttpResponse:
    """
    Vue responsable de la création d'une nouvelle épreuve.

    L'utilisateur doit être connecté et membre du groupe "Organisateur".
    """
    return _creer_ou_editer_epreuve(request)


@login_required
@decorators.administrateur_epreuve_required
def editer_epreuve(request: HttpRequest, epreuve_id: int) -> HttpResponse:
    """
    Vue d'édition d'une épreuve existante.

    L'utilisateur doit être membre du comité de l'épreuve pour accéder à cette page.

    Args:
        request: La requête HTTP.
        epreuve_id: Identifiant de l'épreuve à éditer.

    Returns:
        HttpResponse: Redirection ou affichage du formulaire d’édition.
    """
    epreuve = request.epreuve  # Injecté par le décorateur
    if not epreuve.a_pour_membre_comite(request.user):
        return HttpResponseForbidden("Seuls les membres du comité d'organisation peuvent consulter cette page.")

    return _creer_ou_editer_epreuve(request, nouvelle=False, epreuve=epreuve)


def _creer_ou_editer_epreuve(
        request: HttpRequest,
        nouvelle: bool = True,
        epreuve: Optional[Epreuve] = None
) -> HttpResponse:
    """
    Gère la création ou la modification d'une épreuve via un formulaire unique.

    Si `epreuve` est fourni, on est en édition. Sinon, on est en création.

    - Remplit le formulaire
    - Valide et sauvegarde les données
    - Gère les domaines autorisés et le cache

    Args:
        request (HttpRequest): La requête HTTP entrante.
        nouvelle (bool): True pour une création, False pour une édition.
        epreuve (Optional[Epreuve]): L'épreuve à modifier, ou None pour une création.

    Returns:
        HttpResponse: La page HTML contenant le formulaire ou une redirection après succès.
    """
    domaines_autorises: str = ""
    if epreuve:
        domaines_autorises = epreuve.domaines_autorises_str()

    if request.method == 'POST':
        form: EpreuveForm = EpreuveForm(request.POST, instance=epreuve)

        if form.is_valid():
            epreuve = enregistrer_formulaire_epreuve(
                form, request.user, nouvelle, request.POST.getlist("exercice_order")
            )

            messages.success(
                request,
                f"L'épreuve {epreuve.nom} a été {'créée' if nouvelle else 'mise à jour'} avec succès."
            )
            return redirect('espace_organisateur')
    else:
        form = EpreuveForm(instance=epreuve, initial={'domaines_autorises': domaines_autorises})

    exercices = epreuve.exercices_ordonnes() if epreuve else None
    return render(request, 'intranet/creer_epreuve.html', {
        'form': form,
        'epreuve': epreuve,
        'exercices': exercices,
    })


@login_required
@decorators.organisateur_required
def importer_epreuve_json(request: HttpRequest) -> HttpResponse:
    """
    Permet à un organisateur d'importer une épreuve complète depuis un fichier JSON.
    Crée l'épreuve, les exercices et les jeux de test associés dans une transaction atomique.

    Args:
        request (HttpRequest): La requête HTTP POST avec un fichier JSON.

    Returns:
        HttpResponse: Page d'importation (GET) ou redirection vers l'espace organisateur (POST).
    """
    if request.method == "POST":
        fichier_json = request.FILES.get("json_file")
        if not fichier_json:
            messages.error(request, "Aucun fichier n’a été sélectionné.")
            return redirect('importer_epreuve_json')

        try:
            donnees = json.load(fichier_json)
        except json.JSONDecodeError:
            messages.error(request, "Le fichier n’est pas un JSON valide.")
            return redirect('importer_epreuve_json')

        nouvelle_epreuve = importer_epreuve(request.user, donnees)
        messages.success(request, f"L’épreuve « {nouvelle_epreuve.nom} » a été importée avec succès.")
        return redirect('espace_organisateur')

    return render(request, 'intranet/importer_epreuve_json.html')


@login_required
@decorators.organisateur_required
def espace_organisateur(request: HttpRequest) -> HttpResponse:
    """Liste les épreuves dont l'utilisateur est membre du comité."""
    epreuves = Epreuve.pour_liste_organisateur(request.user)
    return render(request, "intranet/espace_organisateur.html", {
        "epreuves": epreuves,
        "olympiades_epreuve_id": int(getattr(settings, "OLYMPIADES_EPREUVE_ID", 0) or 0),
    })


@login_required
@decorators.organisateur_required
def groupes_organisateur(request: HttpRequest) -> HttpResponse:
    """Affiche les groupes gérés par l'organisateur."""
    groupes = GroupeParticipant.pour_liste_organisateur(request.user)
    return render(request, "intranet/groupes_organisateur.html", {"groupes": groupes})


@login_required
@decorators.organisateur_required
@decorators.membre_comite_required
def gerer_epreuve(request: HttpRequest, epreuve_id: int, section: str) -> HttpResponse:
    """Charge uniquement les données de la section de gestion demandée."""
    epreuve = request.epreuve
    est_referent = request.user.pk == epreuve.referent_id
    contexte = {
        "epreuve": epreuve,
        "est_referent": est_referent,
        "section": section,
    }

    if section == "exercices":
        contexte["exercices"] = epreuve.exercices_pour_gestion()
    elif section == "groupes":
        contexte["groupes"] = epreuve.groupes_pour_gestion()
    elif section == "comite":
        contexte["membres"] = epreuve.membres_pour_gestion()
    elif section != "suppression":
        raise Http404("Section de gestion introuvable.")
    elif not est_referent:
        return HttpResponseForbidden("La suppression est réservée au référent de l’épreuve.")

    return render(request, "intranet/gerer_epreuve.html", contexte)


@login_required
def change_password_generic(request, template, vue):
    form = PasswordChangeForm(request.user, request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()

        #  Maintenir la session de l'utilisateur
        update_session_auth_hash(request, user)
        messages.success(request, 'Votre mot de passe a été mis à jour avec succès!')
        return redirect(
            vue)  # Rediriger vers une URL spécifique après la mise à jour réussie

    return render(request, template, {'form': form})


@login_required
@decorators.participant_required
def change_password_participant(request):
    return change_password_generic(request, "intranet/change_password_participant.html",
                                   "espace_participant")


@login_required
@decorators.organisateur_required
def change_password_organisateur(request):
    return change_password_generic(request, "intranet/change_password_organisateur.html",
                                   "espace_organisateur")


@login_required
@decorators.administrateur_groupe_required
def envoyer_email_participants(request: HttpRequest, groupe_id: int) -> HttpResponse:
    groupe: GroupeParticipant = getattr(request, 'groupe', None)
    email_contact = envoyer_identifiants(groupe)
    if email_contact:
        messages.success(request, f"L'email a été envoyé avec succès à {email_contact}.")
    else:
        messages.error(request, "Aucun email de contact trouvé pour ce groupe.")

    return redirect('espace_organisateur')


@login_required
@decorators.organisateur_required
@decorators.resolve_hashid_param("user_id")
def reset_password(request, user_id):
    try:
        user = User.objects.get(id=user_id)
        user.is_active = False
        user.set_unusable_password()  # Rend le mot de passe actuel inutilisable
        user.save()
        messages.success(request, 'Le compte utilisateur est prêt pour une réinitialisation de mot de passe.')
    except User.DoesNotExist:
        messages.error(request, 'Utilisateur non trouvé.')
    return redirect('espace_organisateur')


@login_required
@decorators.organisateur_required
def exporter_inscriptions_olympiades_csv(request: HttpRequest) -> HttpResponse:
    id_olympiades: int = int(getattr(settings, "OLYMPIADES_EPREUVE_ID", 0) or 0)
    if id_olympiades == 0:
        return HttpResponseForbidden("Export indisponible : OLYMPIADES_EPREUVE_ID non configuré.")

    contenu = exporter_inscriptions(id_olympiades, request.user)
    if contenu is None:
        return HttpResponseForbidden("Accès interdit.")

    horodatage = timezone.now().strftime("%Y%m%d-%H%M%S")
    nom_fichier = f"inscriptions_olympiades_epreuve_{id_olympiades}_{horodatage}.csv"

    response = HttpResponse(contenu, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'
    return response
