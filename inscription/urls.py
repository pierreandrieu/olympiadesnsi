from django.urls import path
from . import views
from . import views_olympiades, views_enseignants

urlpatterns = [
    path("confirmation-envoi/", views.confirmation_envoi_lien_email, name="confirmation_envoi_lien_email"),
    path("get_domaines/<str:hash_epreuve_id>/", views.get_domaines_for_epreuve, name="get_domaines_for_epreuve"),
    path("", views.inscription_demande, name="inscription_demande"),

    path("<str:token>/", views.inscription_par_token, name="inscription_par_token"),

    path(
        "olympiades/<str:token>/inscription/<int:inscription_id>/supprimer/",
        views_olympiades.olympiades_supprimer_inscription,
        name="olympiades_supprimer_inscription",
    ),
    # Olympiades
    path("olympiades/guide/", views_olympiades.olympiades_guide, name="olympiades_guide"),
    path("olympiades/<str:token>/guide/", views_olympiades.olympiades_guide_portail, name="olympiades_guide_portail"),
    path(
        "olympiades/infos-etablissement/",
        views_olympiades.olympiades_infos_etablissement,
        name="olympiades_infos_etablissement",
    ),

    path("olympiades/demande-lien/", views_olympiades.olympiades_demande_lien, name="olympiades_demande_lien"),
    path("olympiades/connexion/", views_enseignants.connexion_enseignant, name="olympiades_connexion_enseignant"),
    path("olympiades/deconnexion/", views_enseignants.deconnexion_enseignant, name="olympiades_deconnexion_enseignant"),
    path("olympiades/<str:token>/compte/", views_enseignants.definir_compte_enseignant, name="olympiades_definir_compte_enseignant"),
    path("olympiades/<str:token>/", views_olympiades.olympiades_portail, name="olympiades_portail"),
    path(
        "olympiades/<str:token>/inscription/<int:inscription_id>/zip/",
        views_olympiades.telecharger_zip_inscription,
        name="olympiades_telecharger_zip",
    ),

    path(
        "olympiades/<str:token>/inscription/<int:inscription_id>/associations/",
        views_olympiades.olympiades_associer_codes,
        name="olympiades_associer_codes",
    ),
    path("olympiades/<str:token>/nouvelle/", views_olympiades.olympiades_nouvelle_inscription,
         name="olympiades_nouvelle_inscription"),
    path("olympiades/<str:token>/inscription/<int:inscription_id>/", views_olympiades.olympiades_editer_inscription,
         name="olympiades_editer_inscription"),

    # inscription/urls.py

    # Annales
    path(
        "olympiades/<str:token>/annales/inscrire/",
        views_olympiades.annales_inscrire,
        name="annales_inscrire",
    ),
    path(
        "olympiades/<str:token>/annales/<int:inscription_annales_id>/telecharger/",
        views_olympiades.annales_telecharger_zip,
        name="annales_telecharger_zip",
    ),
    path(
        "olympiades/<str:token>/annales/<int:inscription_annales_id>/zip/",
        views_olympiades.annales_telecharger_zip,
        name="annales_telecharger_zip",
    ),
    path(
        "olympiades/<str:token>/mots-de-passe/",
        views_olympiades.olympiades_mots_de_passe,
        name="olympiades_mots_de_passe",
    ),
    path(
        "olympiades/<str:token>/mots-de-passe/<int:user_id>/reset/",
        views_olympiades.olympiades_reset_mot_de_passe,
        name="olympiades_reset_mot_de_passe",
    ),
]
