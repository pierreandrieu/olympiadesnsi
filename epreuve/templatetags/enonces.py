from django import template
from django.utils.safestring import mark_safe

from epreuve.services.enonces import nettoyer_enonce

register = template.Library()

@register.filter
def html_enonce(valeur):
    return mark_safe(nettoyer_enonce(valeur))
