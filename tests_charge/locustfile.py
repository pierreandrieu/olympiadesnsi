"""Connexion, ouverture de l'épreuve et soumissions de comptes fictifs."""

import csv
import json
import logging
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import gevent
from gevent.queue import Empty, Queue
from locust import HttpUser, between, events, task
from locust.exception import StopUser

comptes = Queue()
logger = logging.getLogger(__name__)


def _cible_locale(hote):
    cible = urlsplit(hote or EquipeOlympiades.host)
    return cible.scheme == "http" and cible.hostname in {"127.0.0.1", "localhost"}


@events.test_start.add_listener
def charger_comptes(environment, **kwargs):
    global comptes
    comptes = Queue()
    chemin = Path(os.environ.get("OLYMPIADES_CHARGE_CSV", "tests_charge/comptes.csv"))
    try:
        if not _cible_locale(environment.host):
            raise ValueError("Ce scénario utilise uniquement le serveur local.")
        with chemin.open(encoding="utf-8", newline="") as fichier:
            lignes = list(csv.DictReader(fichier))
        if not lignes or any(
            not all(ligne.get(cle) for cle in ("username", "password", "epreuve"))
            for ligne in lignes
        ):
            raise ValueError("CSV vide ou colonnes username, password et epreuve incomplètes.")
        if len({ligne["username"] for ligne in lignes}) != len(lignes):
            raise ValueError("Chaque équipe doit disposer d'un compte distinct.")
        options = environment.parsed_options
        nombre_utilisateurs = getattr(options, "num_users", None)
        if nombre_utilisateurs and nombre_utilisateurs > len(lignes):
            raise ValueError(
                f"{nombre_utilisateurs} équipes demandées, {len(lignes)} comptes préparés."
            )
    except (OSError, ValueError) as erreur:
        logger.error("%s", erreur)
        environment.process_exit_code = 2
        gevent.spawn(environment.runner.quit)
        return

    for compte in lignes:
        comptes.put(compte)


class EquipeOlympiades(HttpUser):
    host = "http://127.0.0.1:8009"
    wait_time = between(1.5, 3.5)

    def on_start(self):
        if not _cible_locale(self.host):
            raise StopUser("Ce scénario utilise uniquement le serveur local.")
        try:
            compte = comptes.get_nowait()
        except Empty as erreur:
            raise StopUser("Le fichier CSV ne contient pas assez de comptes.") from erreur

        hash_epreuve = compte["epreuve"]
        self.url_soumission = f"/epreuve/{hash_epreuve}/soumettre/"
        self.indice_exercice = 0

        url_connexion = "/login/participant/"
        with self.client.get(
            url_connexion, name="Connexion • formulaire", allow_redirects=False, catch_response=True
        ) as reponse:
            if reponse.status_code != 200 or not self.client.cookies.get("csrftoken"):
                reponse.failure("Formulaire de connexion ou jeton CSRF manquant.")
                raise StopUser()

        with self.client.post(
            url_connexion,
            name="Connexion • authentification",
            allow_redirects=False,
            catch_response=True,
            data={
                "username": compte["username"],
                "password": compte["password"],
                "csrfmiddlewaretoken": self.client.cookies["csrftoken"],
            },
        ) as reponse:
            if (
                reponse.status_code != 302
                or reponse.headers.get("Location") != "/intranet/participant/espace/"
            ):
                reponse.failure("La connexion n'a pas ouvert l'espace participant.")
                raise StopUser()

        with self.client.get(
            f"/epreuve/{hash_epreuve}/afficher/",
            name="Épreuve • ouverture",
            allow_redirects=False,
            catch_response=True,
        ) as reponse:
            if reponse.status_code != 200:
                reponse.failure("L'épreuve n'a pas pu être ouverte.")
                raise StopUser()
            bloc = re.search(
                r'<script[^>]+id="exercises-data"[^>]*>(.*?)</script>', reponse.text, re.S
            )
            try:
                self.exercices = [
                    exercice["id"] for exercice in json.loads(bloc.group(1) if bloc else "[]")
                ]
            except (KeyError, TypeError, ValueError):
                self.exercices = []
            if not self.exercices:
                reponse.failure("Aucun exercice chargé pour l'équipe.")
                raise StopUser()

    @task
    def soumettre(self):
        exercice_id = self.exercices[self.indice_exercice]
        self.indice_exercice = (self.indice_exercice + 1) % len(self.exercices)
        with self.client.post(
            self.url_soumission,
            name="Épreuve • soumission",
            allow_redirects=False,
            catch_response=True,
            headers={"X-CSRFToken": self.client.cookies["csrftoken"]},
            json={
                "exercice_id": exercice_id,
                "code_soumis": "print(42)",
                "solution_instance": "42",
            },
        ) as reponse:
            try:
                valide = reponse.status_code == 200 and reponse.json().get("reponse_valide") is True
            except ValueError:
                valide = False
            if not valide:
                reponse.failure(f"Réponse fictive non validée (HTTP {reponse.status_code}).")
