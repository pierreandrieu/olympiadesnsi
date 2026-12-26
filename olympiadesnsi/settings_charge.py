"""Configuration du banc de charge local et de sa base PostgreSQL jetable."""

import os

# Seuls les paramètres de la base de simulation sont configurables.
# Le nom, le rôle et l’hôte restent fixes pour éviter une cible de production.
mot_de_passe_charge = os.getenv("CHARGE_DB_PASSWORD", "charge_locale")
port_charge = os.getenv("CHARGE_DB_PORT", "5432")

for cle, valeur in {
    "SECRET_KEY": "olympiades-charge-locale",
    "EMAIL_HOST": "127.0.0.1",
    "EMAIL_PORT": "25",
    "ADMIN_NAME": "Olympiades – simulation",
    "EMAIL_HOST_USER": "charge@example.org",
    "ADMIN_EMAIL": "charge@example.org",
    "EMAIL_WITH_PASSWORD": "False",
    "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    "EMAIL_USE_TLS": "False",
    "EMAIL_USE_SSL": "False",
    "SESSION_COOKIE_SECURE": "False",
    "CSRF_COOKIE_SECURE": "False",
    "SECURE_SSL_REDIRECT": "False",
    "NAME_OLYMPIADESNSI_DB": "olympiades_charge",
    "USER_ADMIN_OLYMPIADESNSI_DB": "olympiades_charge",
    "PASSWORD_ADMIN_OLYMPIADESNSI_DB": mot_de_passe_charge,
    "HOST_DB": "127.0.0.1",
    "CAPTCHA": "False",
    "OLYMPIADES_EPREUVE_ID": "0",
    "OLYMPIADES_DATE_LIMITE_INSCRIPTION_STR": "",
    "RATELIMIT_REDIS_URL": "",
}.items():
    os.environ[cle] = valeur

from .settings import *

SIMULATION_CHARGE = True
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
CAPTCHA = False
RATELIMIT_ENABLE = False  # Les équipes simulées arrivent de la même adresse locale.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": os.path.join(BASE_DIR, "cache_django_charge"),
        "TIMEOUT": None,
        "OPTIONS": {"MAX_ENTRIES": 20000},
    }
}
RATELIMIT_USE_CACHE = "default"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "olympiades_charge",
        "USER": "olympiades_charge",
        "PASSWORD": mot_de_passe_charge,
        "HOST": "127.0.0.1",
        "PORT": port_charge,
    },
}
