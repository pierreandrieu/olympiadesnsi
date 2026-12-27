from django.contrib import admin

from epreuve.models import (
    Epreuve, Exercice, GroupeParticipeAEpreuve, JeuDeTest, MembreComite,
    UserEpreuve, UserExercice,
)
from olympiadesnsi.admin_utils import ConsultationAdmin


@admin.register(Epreuve)
class EpreuveAdmin(ConsultationAdmin):
    list_display = ("nom", "code", "date_debut", "date_fin", "referent")
    search_fields = ("nom", "code", "referent__username")
    list_filter = ("temps_limite", "inscription_externe")
    list_select_related = ("referent",)
    exclude = ("groupes_participants", "comite")


@admin.register(Exercice)
class ExerciceAdmin(ConsultationAdmin):
    list_display = ("titre", "epreuve", "numero", "type_exercice", "bareme")
    search_fields = ("titre", "epreuve__nom")
    list_filter = ("epreuve", "type_exercice")
    list_select_related = ("epreuve",)


@admin.register(JeuDeTest)
class JeuDeTestAdmin(ConsultationAdmin):
    list_display = ("id", "exercice")
    search_fields = ("exercice__titre", "exercice__epreuve__nom")
    list_filter = ("exercice__epreuve",)
    list_select_related = ("exercice",)


@admin.register(UserEpreuve)
class ParticipationAdmin(ConsultationAdmin):
    list_display = ("participant", "epreuve", "debut_epreuve")
    search_fields = ("participant__username", "epreuve__nom")
    list_filter = ("epreuve",)
    list_select_related = ("participant", "epreuve")


@admin.register(UserExercice)
class RenduAdmin(ConsultationAdmin):
    list_display = ("participant", "exercice", "nb_soumissions")
    search_fields = ("participant__username", "exercice__titre")
    list_filter = ("exercice__epreuve",)
    list_select_related = ("participant", "exercice")


@admin.register(GroupeParticipeAEpreuve)
class GroupeEpreuveAdmin(ConsultationAdmin):
    list_display = ("groupe", "epreuve")
    search_fields = ("groupe__nom", "epreuve__nom")
    list_filter = ("epreuve",)
    list_select_related = ("groupe__referent", "epreuve")


@admin.register(MembreComite)
class ComiteAdmin(ConsultationAdmin):
    list_display = ("epreuve", "membre")
    search_fields = ("membre__username", "epreuve__nom")
    list_select_related = ("epreuve", "membre")
