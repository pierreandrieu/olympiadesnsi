from django.contrib import admin

from inscription.models import (
    AnonymatEpreuveEcrite, CompteEnseignant, CompteurParticipantsAssocies, Etablissement,
    InscripteurExterne, InscriptionAnnales, InscriptionDomaine,
    InscriptionExterne, InscriptionOlympiades, InscriptionOlympiadesGroupe,
)
from olympiadesnsi.admin_utils import ConsultationAdmin


@admin.register(Etablissement)
class EtablissementAdmin(ConsultationAdmin):
    list_display = ("code_uai", "nom", "commune", "email")
    search_fields = ("code_uai", "nom", "commune", "email")


@admin.register(InscriptionOlympiades)
class OlympiadesAdmin(ConsultationAdmin):
    list_display = ("etablissement", "email_enseignant", "epreuve",
                    "nb_candidats_ecrit", "nb_equipes_pratique")
    search_fields = ("code_uai", "email_enseignant", "etablissement__nom")
    list_filter = ("epreuve",)
    list_select_related = ("etablissement", "epreuve")


@admin.register(InscriptionAnnales)
class AnnalesAdmin(ConsultationAdmin):
    list_display = ("email_enseignant", "epreuve", "date_creation")
    search_fields = ("email_enseignant", "epreuve__nom")
    list_filter = ("epreuve",)
    list_select_related = ("epreuve",)


@admin.register(InscriptionExterne)
class LienAdmin(ConsultationAdmin):
    list_display = ("id", "inscripteur", "epreuve", "date_creation", "token_est_utilise", "est_valide")
    search_fields = ("inscripteur__email", "epreuve__nom")
    list_filter = ("epreuve", "token_est_utilise")
    list_select_related = ("inscripteur", "epreuve")
    exclude = ("token",)


@admin.register(InscriptionOlympiadesGroupe)
class InscriptionGroupeAdmin(ConsultationAdmin):
    list_display = ("inscription", "groupe", "type_groupe", "numero")
    search_fields = ("inscription__email_enseignant", "groupe__nom")
    list_filter = ("type_groupe", "inscription__epreuve")
    list_select_related = ("inscription", "groupe__referent")


@admin.register(AnonymatEpreuveEcrite)
class AnonymatAdmin(ConsultationAdmin):
    list_display = ("etablissement", "numero", "epreuve", "actif")
    search_fields = ("etablissement__code_uai", "etablissement__nom")
    list_filter = ("epreuve", "actif")
    list_select_related = ("etablissement", "epreuve")


@admin.register(InscripteurExterne)
class InscripteurAdmin(ConsultationAdmin):
    list_display = ("email", "date_creation")
    search_fields = ("email",)


@admin.register(InscriptionDomaine)
class DomaineAdmin(ConsultationAdmin):
    list_display = ("domaine", "epreuve")
    search_fields = ("domaine", "epreuve__nom")
    list_select_related = ("epreuve",)


@admin.register(CompteurParticipantsAssocies)
class CompteurAdmin(ConsultationAdmin):
    list_display = ("organisateur", "nb_participants_associes")
    search_fields = ("organisateur__username",)
    list_select_related = ("organisateur",)

@admin.register(CompteEnseignant)
class CompteEnseignantAdmin(ConsultationAdmin):
    list_display = ("email_connexion", "date_creation")
    search_fields = ("email_connexion",)
    list_select_related = ("inscripteur", "utilisateur")
