"""Recette Django sur le PostgreSQL natif de la machine."""

from decouple import config

from .settings_charge import *

SIMULATION_CHARGE = False
DATABASES["default"].update(
    PORT=config("OLYMPIADES_TEST_DB_PORT", default="5432"),
    PASSWORD=config("OLYMPIADES_TEST_DB_PASSWORD"),
)
