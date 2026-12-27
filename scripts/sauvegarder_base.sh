#!/usr/bin/env bash
# Sauvegarde logique PostgreSQL de cette instance uniquement, sans arrêt du site.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

racine="$(pwd -P)"
repertoire="${OLYMPIADES_REPERTOIRE_SAUVEGARDES:-$HOME/sauvegardes-olympiades}"
mkdir -p -m 700 -- "$repertoire"
repertoire="$(cd -- "$repertoire" && pwd -P)"
if [[ "$repertoire" == "$racine" || "$repertoire" == "$racine/"* ]]; then
    echo "Les sauvegardes doivent rester hors du dépôt et du contexte Docker." >&2
    exit 1
fi
if [[ ! -O "$repertoire" || "$(stat -c '%a' -- "$repertoire")" != 700 ]]; then
    echo "Le dossier de sauvegarde doit appartenir à l'utilisateur courant et avoir le mode 700." >&2
    exit 1
fi

# Empêche deux sauvegardes de se chevaucher (cron, lancement manuel, etc.).
exec 9>"$repertoire/.verrou"
flock -n 9 || { echo "Une sauvegarde est déjà en cours." >&2; exit 1; }

# Lire le nom réellement utilisé par Django, pas celui d'une base système.
# Le paramètre explicite permet de sauvegarder même si web est arrêté.
base="${OLYMPIADES_BASE_SAUVEGARDE:-}"
if [[ -z "$base" ]]; then
    base="$(docker compose exec -T web printenv NAME_OLYMPIADESNSI_DB)"
fi
if [[ -z "$base" || "$base" == postgres || "$base" == template0 || "$base" == template1 || "$base" == *$'\n'* ]]; then
    echo "Nom de la base Olympiades absent ou non autorisé." >&2
    exit 1
fi

temporaire="$(mktemp "$repertoire/.sauvegarde-XXXXXXXX")"
trap 'rm -f -- "$temporaire"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
destination="$repertoire/olympiades-$(date -u +%Y%m%dT%H%M%SZ).dump"

# Utiliser les outils du conteneur PostgreSQL, de la même version que la base.
# Aucun mot de passe n'est transmis dans les arguments ou affiché.
docker compose exec -T db sh -eu -c '
    export PGPASSWORD="${POSTGRES_PASSWORD:-}"
    exec pg_dump --no-password --format=custom --username="${POSTGRES_USER:-postgres}" --dbname="$1"
' sh "$base" > "$temporaire"

test -s "$temporaire"
# Lecture intégrale de l'archive, sans connexion ni restauration dans la base.
docker compose exec -T db pg_restore --file=/dev/null < "$temporaire"

# Publier uniquement une archive complète et validée ; ne pas écraser une copie.
ln -- "$temporaire" "$destination"
rm -f -- "$temporaire"

# Rotation uniquement après une sauvegarde réussie, sur les noms créés ici.
find "$repertoire" -maxdepth 1 -type f -name 'olympiades-????????T??????Z.dump' -mmin +44640 -delete
printf '%s — Sauvegarde vérifiée : %s (%s octets)\n' "$(date -Is)" "$destination" "$(stat -c '%s' -- "$destination")"
