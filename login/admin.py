from django.contrib import admin

from login.models import PremiereConnexionEquipe
from olympiadesnsi.admin_utils import ConsultationAdmin


@admin.register(PremiereConnexionEquipe)
class PremiereConnexionAdmin(ConsultationAdmin):
    list_display = ("equipe", "date")
    search_fields = ("equipe__username",)
    list_select_related = ("equipe",)
