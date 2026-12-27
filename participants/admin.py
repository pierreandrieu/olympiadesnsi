from django.contrib import admin

from olympiadesnsi.admin_utils import ConsultationAdmin
from participants.models import GroupeParticipant, ParticipantEstDansGroupe


@admin.register(GroupeParticipant)
class GroupeAdmin(ConsultationAdmin):
    list_display = ("nom", "referent", "date_creation", "statut")
    search_fields = ("nom", "referent__username", "inscription_externe__inscripteur__email")
    list_filter = ("statut",)
    list_select_related = ("referent",)


@admin.register(ParticipantEstDansGroupe)
class AppartenanceAdmin(ConsultationAdmin):
    list_display = ("utilisateur", "groupe", "date_ajout")
    search_fields = ("utilisateur__username", "groupe__nom")
    list_select_related = ("utilisateur", "groupe__referent")
