from django.conf import settings


def static_version(request):
    return {
        'STATIC_VERSION': settings.STATIC_VERSION
    }

def navigation(request):
    """Choix de navigation uniquement ; les vues conservent leurs contrôles d'accès."""
    from inscription.services.acces_enseignant import compte_de_session

    utilisateur = getattr(request, "user", None)
    role = "public"
    token_navigation = None
    if getattr(request, "acces_enseignant", None) is not None:
        role = "enseignant"
        token_navigation = request.resolver_match.kwargs.get("token")
    elif utilisateur is not None and utilisateur.is_authenticated:
        groupes = set(utilisateur.groups.values_list("name", flat=True))
        if "Organisateur" in groupes:
            role = "organisateur"
        elif "Participant" in groupes:
            role = "participant"
        elif compte_de_session(request):
            role = "enseignant"
            token_navigation = "compte"
    return {"role_navigation": role, "token_navigation": token_navigation}
