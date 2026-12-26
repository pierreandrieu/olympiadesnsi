"""Nettoyage commun du HTML des énoncés, anciens et nouveaux."""
from functools import lru_cache

import nh3

BALISES = {
    "p", "br", "div", "span", "strong", "b", "em", "i", "u", "s",
    "sub", "sup", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li",
    "pre", "code", "blockquote", "table", "thead", "tbody", "tfoot",
    "tr", "td", "th", "caption", "hr", "a",
}
CLASSES = {"enonce-consigne", "enonce-exemple", "enonce-remarque", "enonce-reponse"}
ALIGNEMENTS = {"ql-align-center", "ql-align-right", "ql-align-justify"}

@lru_cache(maxsize=128)
def nettoyer_enonce(enonce: str | None) -> str:
    """Conserve le contenu pédagogique, pas le HTML actif ni les styles de page."""
    return nh3.clean(
        enonce or "",
        tags=BALISES,
        clean_content_tags={"script", "style", "iframe", "object", "embed", "svg", "math"},
        attributes={
            "*": {"style"},
            "a": {"href", "title"},
            "td": {"colspan", "rowspan"}, "th": {"colspan", "rowspan", "scope"},
            "ol": {"start"}, "li": {"value"},
        },
        allowed_classes={balise: CLASSES | ALIGNEMENTS for balise in BALISES - {"a"}},
        filter_style_properties={"color", "background-color", "font-weight", "font-style",
                                 "text-decoration", "text-align", "vertical-align"},
        url_schemes={"http", "https", "mailto"},
    )
