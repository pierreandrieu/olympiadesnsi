"""Connexion et création facultative d'un compte à partir d'un lien vérifié."""
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import MaxLengthValidator, validate_email
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST
from django_ratelimit.decorators import ratelimit

from inscription.models import CompteEnseignant, InscripteurExterne, InscriptionExterne
from inscription.services.acces_enseignant import (
    ACCES_COMPTE, compte_de_session, comptes_enseignants_actifs, epreuve_courante,
)


class ConnexionEnseignantForm(forms.Form):
    email = forms.EmailField(label="Adresse académique", max_length=100,
                             widget=forms.EmailInput(attrs={"autocomplete": "username"}))
    password = forms.CharField(label="Mot de passe", strip=False, max_length=1024,
                               widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))


class MotDePasseEnseignantForm(SetPasswordForm):
    def __init__(self, utilisateur, *args, **kwargs):
        super().__init__(utilisateur, *args, **kwargs)
        for champ in ("new_password1", "new_password2"):
            self.fields[champ].max_length = 1024
            self.fields[champ].validators.append(MaxLengthValidator(1024))


def cle_email(groupe, request):
    return (request.POST.get("email") or "").strip().casefold()


def reponse_privee(request, template, contexte):
    reponse = render(request, template, contexte)
    reponse["Referrer-Policy"] = "same-origin"
    return reponse


@never_cache
@csrf_protect
@sensitive_post_parameters("password")
@require_http_methods(["GET", "POST"])
@ratelimit(key="ip", rate="30/m", method="POST", block=True)
@ratelimit(key="ip", rate="200/h", method="POST", block=True)
@ratelimit(key=cle_email, rate="12/m", method="POST", block=True)
def connexion_enseignant(request):
    if request.method == "GET" and not request.GET.get("changer") and compte_de_session(request):
        return redirect("olympiades_portail", token=ACCES_COMPTE)
    formulaire = ConnexionEnseignantForm(request.POST if request.method == "POST" else None)
    if formulaire.is_valid():
        email = formulaire.cleaned_data["email"].casefold()
        compte = comptes_enseignants_actifs().filter(
            email_connexion=email,
        ).select_related("utilisateur").first()
        # Le backend Django effectue aussi un calcul de hachage si l'identifiant n'existe pas.
        utilisateur = authenticate(request,
            username=compte.utilisateur.username if compte else "enseignant-inexistant",
            password=formulaire.cleaned_data["password"],
        )
        if compte and utilisateur and utilisateur.pk == compte.utilisateur_id:
            login(request, utilisateur)
            return redirect("olympiades_portail", token=ACCES_COMPTE)
        formulaire.add_error(None, "Adresse académique ou mot de passe incorrect.")
    return reponse_privee(request, "inscription/enseignant_connexion.html", {"form": formulaire})


def _lien_courant(token, *, verrou=False):
    if token == ACCES_COMPTE:
        raise Http404
    epreuve = epreuve_courante()
    if not epreuve:
        raise Http404
    liens = InscriptionExterne.objects.filter(epreuve=epreuve, token=token)
    if verrou:
        liens = liens.select_for_update()
    return get_object_or_404(liens)


def _utilisateur_du_compte(compte, email):
    if compte:
        if not comptes_enseignants_actifs().filter(pk=compte.pk).exists():
            raise PermissionDenied
        return compte.utilisateur
    # L'adresse est l'identifiant présenté dans l'interface, pas une clé de rattachement
    # à un compte Django préexistant. On n'attribue ni groupe ni privilège.
    return User(username=f"enseignant-{uuid4().hex}", email=email)


@never_cache
@csrf_protect
@sensitive_post_parameters("new_password1", "new_password2")
@require_http_methods(["GET", "POST"])
@ratelimit(key="ip", rate="20/m", method="POST", block=True)
def definir_compte_enseignant(request, token):
    lien = _lien_courant(token)
    if not lien.est_valide:
        return reponse_privee(request, "inscription/erreur_lien_expire.html", {})
    email = lien.inscripteur_id
    # Ne jamais accepter d'adresse transmise par le formulaire.
    try:
        validate_email(email)
    except ValidationError as erreur:
        raise PermissionDenied from erreur
    compte = CompteEnseignant.objects.filter(inscripteur_id=email).select_related("utilisateur").first()
    utilisateur = _utilisateur_du_compte(compte, email)
    formulaire = MotDePasseEnseignantForm(utilisateur, request.POST if request.method == "POST" else None)
    if request.method == "POST" and formulaire.is_valid():
        try:
            with transaction.atomic():
                # Un même enseignant ne peut pas créer deux comptes via deux liens concurrents.
                inscripteur = InscripteurExterne.objects.select_for_update().get(pk=email)
                lien = _lien_courant(token, verrou=True)
                if not lien.est_valide or lien.inscripteur_id != inscripteur.pk:
                    return reponse_privee(request, "inscription/erreur_lien_expire.html", {})
                compte = CompteEnseignant.objects.filter(inscripteur=inscripteur).select_related("utilisateur").first()
                utilisateur = _utilisateur_du_compte(compte, email)
                if compte:
                    utilisateur = User.objects.select_for_update().get(pk=utilisateur.pk)
                # Revalide le mot de passe par rapport à l'identité réellement verrouillée.
                formulaire = MotDePasseEnseignantForm(utilisateur, request.POST)
                if formulaire.is_valid():
                    utilisateur = formulaire.save()
                    if not compte:
                        CompteEnseignant.objects.create(
                            inscripteur=inscripteur, utilisateur=utilisateur,
                            email_connexion=email.casefold(),
                        )
                    # Consomme les liens de cette session de concours lors d'une définition de mot de passe.
                    InscriptionExterne.objects.filter(
                        inscripteur=inscripteur, epreuve_id=lien.epreuve_id,
                        token_est_utilise=False,
                    ).update(token_est_utilise=True)
                else:
                    request.acces_enseignant = lien
                    return reponse_privee(request, "inscription/enseignant_definir_compte.html", {
                        "form": formulaire, "email": email, "token": token, "compte_existant": bool(compte),
                    })
        except IntegrityError:
            # Par exemple une ancienne identité distincte avec une adresse différant seulement par la casse.
            formulaire.add_error(None, "Ce compte ne peut pas être créé automatiquement. Contactez l’organisation.")
        else:
            authentifie = authenticate(request, username=utilisateur.username,
                password=formulaire.cleaned_data["new_password1"])
            if authentifie and authentifie.pk == utilisateur.pk:
                login(request, authentifie)
                messages.success(request, "Votre mot de passe a été défini.")
                return redirect("olympiades_portail", token=ACCES_COMPTE)
            return redirect("olympiades_connexion_enseignant")
    if lien.est_valide:
        request.acces_enseignant = lien
    return reponse_privee(request, "inscription/enseignant_definir_compte.html", {
        "form": formulaire, "email": email, "token": token, "compte_existant": bool(compte),
    })


@never_cache
@csrf_protect
@require_POST
def deconnexion_enseignant(request):
    if compte_de_session(request):
        logout(request)
    return redirect("olympiades_connexion_enseignant")
