"""Consultation des objets métier sans contourner leurs services de modification."""
from django.contrib import admin


class ConsultationAdmin(admin.ModelAdmin):
    """Réservé aux superutilisateurs : les écritures passent par les vues métier."""

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
