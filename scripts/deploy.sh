#!/usr/bin/env bash
# Déploie les Olympiades de NSI depuis le clone du VPS.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

domaine=${DOMAINE_OLYMPIADES:-ac-versailles.olympiades-nsi.fr}
url_locale=${URL_LOCALE_OLYMPIADES:-http://127.0.0.1:8002/}

printf '%s\n' 'Mise à jour du dépôt'
git pull --ff-only
# Les ressources sont préparées et versionnées depuis le poste de développement.
bash scripts/verifier_ressources_client.sh
bash scripts/write_static_version.sh

printf '%s\n' "Vérification de Compose et construction de l'image web"
docker compose config --quiet
docker compose build web

printf '%s\n' 'Vérifications Django et migrations'
docker compose up -d --wait --wait-timeout 60 db redis
docker compose run --rm -T --no-deps web python manage.py check
printf '%s\n' 'Sauvegarde avant les migrations'
base=$(docker compose run --rm -T --no-deps web printenv NAME_OLYMPIADESNSI_DB)
OLYMPIADES_BASE_SAUVEGARDE="$base" bash scripts/sauvegarder_base.sh
docker compose run --rm -T --no-deps web python manage.py migrate --noinput

printf '%s\n' 'Démarrage du site'
docker compose up -d --no-deps web

# Gunicorn démarre après collectstatic. Laisse au conteneur le temps de répondre.
for (( essai = 1; essai <= 30; essai++ )); do
    if code=$(curl -s --noproxy '*' --max-time 2 -o /dev/null -w '%{http_code}' \
        -H "Host: $domaine" \
        -H 'X-Forwarded-Proto: https' \
        -H 'X-Forwarded-For: 127.0.0.1' \
        "$url_locale") && [[ $code == 200 ]]; then
        printf '%s\n' 'Déploiement terminé, Django répond en HTTP 200.'
        exit 0
    fi
    sleep 1
done

printf 'Django ne répond pas en HTTP 200. Dernier code : %s\n' "${code:-indisponible}" >&2
docker compose logs --tail=80 web >&2
exit 1
