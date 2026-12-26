# Recette et tests de charge

Le banc utilise PostgreSQL local sur `127.0.0.1:5432` par défaut, une base dédiée
`olympiades_charge` et des comptes fictifs. L’application de simulation écoute
sur `127.0.0.1:8009`. Docker et Redis ne sont pas nécessaires. Le serveur local n’envoie pas de courriels. Le scénario
Locust authentifie chaque équipe avec son propre compte et transmet les
jetons CSRF habituels. Le limiteur est désactivé dans les réglages de charge,
car toutes les équipes arrivent de la boucle locale. Ces mesures décrivent
le banc local.

## Lancer la recette PostgreSQL

### Avec PostgreSQL installé sur le poste

Avec la base locale `olympiades_charge` et le rôle du même nom doté du droit
`CREATEDB`, ajoutez `OLYMPIADES_TEST_DB_PASSWORD` dans le fichier `.env` local
avec le mot de passe de ce rôle. Celui-ci doit être distinct du compte habituel
du projet. Le port utilisé est `5432` par défaut. Si nécessaire, configurez
`OLYMPIADES_TEST_DB_PORT` dans le même fichier.

```bash
python manage.py test
```

Django utilisera son profil de test local pour cette commande.

### Avec PostgreSQL dans Docker

Depuis la racine du projet, avec l’environnement virtuel habituel.

```bash
docker compose -p olympiades-charge -f tests_charge/compose.yaml up -d --wait

CHARGE_DB_PORT=55432 .venv/bin/python manage.py test --settings=olympiadesnsi.settings_charge
```

Django crée sa propre base de test et la nettoie à la fin. Pour rejouer uniquement
la recette de bout en bout, ajoutez `olympiadesnsi.tests.test_parcours_concours`
après `manage.py test`. Le scénario complet
crée une épreuve via le formulaire organisateur, envoie le lien d’inscription
dans la boîte de test, inscrit un établissement, récupère les identifiants
dans le ZIP, puis ouvre l’épreuve avec deux équipes. Il vérifie la reprise du
travail, le chronomètre, le quota, les réponses et les deux exports de correction.

## Préparer puis lancer la charge

Utiliser la base locale `olympiades_charge` et le rôle du même nom. Le mot de
passe par défaut `charge_locale` est réservé à cette base fictive locale.
Si nécessaire, définir `CHARGE_DB_PASSWORD` dans chaque terminal utilisé,
par exemple avec `read -rs CHARGE_DB_PASSWORD; export CHARGE_DB_PASSWORD`.
Ces paramètres sont des variables du shell, pas du fichier `.env`.
Pour le PostgreSQL Docker facultatif, exporter `CHARGE_DB_PORT=55432` dans
chaque terminal Django/Gunicorn après avoir démarré le conteneur.
Ne pas utiliser les identifiants de production.

Depuis la racine du projet, activer l’environnement virtuel habituel :

```bash
source .venv/bin/activate
python -m pip install -r tests_charge/requirements.txt
python -m django --version
gunicorn --version
locust --version
```

Vérifier la connexion avant toute création de données :

```bash
python manage.py shell --settings=olympiadesnsi.settings_charge -c 'from django.db import connection; c = connection.cursor(); c.execute("SELECT current_database(), current_user"); print(c.fetchone()); c.close()'
```

Le résultat doit être `('olympiades_charge', 'olympiades_charge')`.
Le cache sur fichiers du banc est isolé dans `cache_django_charge/`.

```bash
.venv/bin/python manage.py migrate --settings=olympiadesnsi.settings_charge
.venv/bin/python manage.py preparer_charge --settings=olympiadesnsi.settings_charge \
  --equipes 5 --exercices 10 --csv tests_charge/fumee.csv
mkdir -p tests_charge/resultats
```

Démarrer le serveur dans un terminal ouvert à la racine du projet.

```bash
DJANGO_SETTINGS_MODULE=olympiadesnsi.settings_charge \
  .venv/bin/gunicorn olympiadesnsi.wsgi:application \
  --bind 127.0.0.1:8009 --workers 3 --access-logfile - --error-logfile -
```

Lancer le scénario dans un autre terminal.

```bash
OLYMPIADES_CHARGE_CSV=tests_charge/fumee.csv \
  .venv/bin/locust -f tests_charge/locustfile.py --headless \
  --host http://127.0.0.1:8009 -u 5 -r 2 -t 25s \
  --csv tests_charge/resultats/fumee
```

| Scénario | Comptes à préparer | Paramètres Locust |
| --- | ---: | --- |
| Vérifier le banc | 5 | `-u 5 -r 2 -t 25s` |
| Montée progressive | 30 | `-u 30 -r 5 -t 1m` |
| Arrivée groupée | 100 | `-u 100 -r 25 -t 1m` |

Pour chaque mesure, générer un nouveau fichier de comptes, l’indiquer dans
`OLYMPIADES_CHARGE_CSV` et choisir un préfixe de rapport distinct avec `--csv`.
Les comptes et leurs soumissions sont conservés dans la base de simulation.
L’option `--initialiser-a-l-ouverture` laisse Django créer les participations
et les rendus au premier affichage. Sans cette option, les équipes sont déjà
inscrites comme lors d’une édition préparée à l’avance.

Vérifier quatre lignes dans le rapport CSV. Le formulaire de connexion,
l’authentification, l’ouverture et la soumission doivent chacune avoir des
requêtes réussies. Comparer les erreurs et les percentiles p95/p99 par étape,
avec le même nombre de processus et de threads d’une mesure à l’autre.

Arrêter Gunicorn avec Ctrl+C. Si le PostgreSQL Docker facultatif est utilisé,
arrêter uniquement son conteneur avec

```bash
docker compose -p olympiades-charge -f tests_charge/compose.yaml stop
```
