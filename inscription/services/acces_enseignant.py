"""Un périmètre commun aux liens temporaires et aux comptes enseignants."""
from dataclasses import dataclass
from functools import wraps

from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache

from epreuve.models import Epreuve
from inscription.models import CompteEnseignant, InscripteurExterne, InscriptionExterne
from olympiadesnsi import settings

ACCES_COMPTE = "compte"


def epreuve_courante():
    return Epreuve.objects.filter(pk=int(getattr(settings, "OLYMPIADES_EPREUVE_ID", 0))).first()


def comptes_enseignants_actifs():
    return CompteEnseignant.objects.filter(
        utilisateur__is_active=True, utilisateur__is_staff=False, utilisateur__is_superuser=False,
    ).exclude(utilisateur__groups__name__in=("Organisateur", "Participant"))


def compte_de_session(request):
    if not request.user.is_authenticated:
        return None
    return comptes_enseignants_actifs().filter(
        utilisateur_id=request.user.pk,
    ).select_related("inscripteur").first()


@dataclass(frozen=True)
class AccesCompteEnseignant:
    epreuve: Epreuve
    inscripteur: InscripteurExterne

    @property
    def epreuve_id(self):
        return self.epreuve.pk

    @property
    def est_valide(self):
        return True


def resoudre_acces(request, token):
    if token == ACCES_COMPTE:
        compte = compte_de_session(request)
        epreuve = epreuve_courante() if compte else None
        if compte and epreuve:
            return AccesCompteEnseignant(epreuve, compte.inscripteur)
        return None
    return InscriptionExterne.objects.select_related("epreuve", "inscripteur").filter(
        token=token, token_est_utilise=False,
    ).first()


def acces_enseignant_requis(vue):
    """Ne laisse jamais le seul mot 'compte' dans l'URL constituer une autorisation."""
    @never_cache
    @wraps(vue)
    def traiter(request, token, *args, **kwargs):
        acces = resoudre_acces(request, token)
        if token == ACCES_COMPTE and acces is None:
            if compte_de_session(request):
                reponse = render(request, "inscription/olympiades_fermees.html")
            else:
                reponse = redirect("olympiades_connexion_enseignant")
        elif acces is None:
            # Préserve le comportement historique pour les liens inconnus.
            raise Http404
        elif not acces.est_valide:
            reponse = render(request, "inscription/erreur_lien_expire.html")
        else:
            request.acces_enseignant = acces
            reponse = vue(request, token, *args, **kwargs)
        reponse["Referrer-Policy"] = "same-origin"
        return reponse
    return traiter
