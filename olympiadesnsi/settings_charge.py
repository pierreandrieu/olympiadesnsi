"""Configuration du banc de charge local et de sa base PostgreSQL jetable."""

import os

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
    "PASSWORD_ADMIN_OLYMPIADESNSI_DB": "charge_locale",
    "HOST_DB": "127.0.0.1",
    "CAPTCHA": "False",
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
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
RATELIMIT_USE_CACHE = "default"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "olympiades_charge",
        "USER": "olympiades_charge",
        "PASSWORD": "charge_locale",
        "HOST": "127.0.0.1",
        "PORT": "55432",
    },
}
