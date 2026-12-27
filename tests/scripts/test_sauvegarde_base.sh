#!/usr/bin/env bash
# Vérification sans Docker, sans accès à une base réelle et sans toucher aux sauvegardes.
set -euo pipefail
racine="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
travail="$(mktemp -d)"
trap 'rm -rf -- "$travail"' EXIT
mkdir -m 700 "$travail/bin" "$travail/sauvegardes"
cat > "$travail/bin/docker" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
if [[ "$*" == "compose exec -T web printenv NAME_OLYMPIADESNSI_DB" ]]; then
    echo olympiadesnsi
elif [[ "$*" == *pg_dump* ]]; then
    [[ "${*: -1}" == olympiadesnsi ]]
    printf 'archive de test'
    [[ "${ECHEC_DUMP:-0}" == 0 ]]
elif [[ "$*" == "compose exec -T db pg_restore --file=/dev/null" ]]; then
    [[ "$(cat)" == "archive de test" ]]
    [[ "${ECHEC_RESTAURATION:-0}" == 0 ]]
else
    echo "Commande Docker inattendue" >&2
    exit 1
fi
MOCK
chmod +x "$travail/bin/docker"
export PATH="$travail/bin:$PATH"
export OLYMPIADES_REPERTOIRE_SAUVEGARDES="$travail/sauvegardes"
ancien="$OLYMPIADES_REPERTOIRE_SAUVEGARDES/olympiades-20000101T010000Z.dump"
printf ancien > "$ancien"
touch -d '32 days ago' "$ancien"
sauvegarder() { bash "$racine/scripts/sauvegarder_base.sh"; }
if ECHEC_DUMP=1 sauvegarder; then exit 1; fi
[[ -f "$ancien" ]]
[[ "$(find "$OLYMPIADES_REPERTOIRE_SAUVEGARDES" -name '*.dump' | wc -l)" == 1 ]]
if ECHEC_RESTAURATION=1 sauvegarder; then exit 1; fi
[[ -f "$ancien" ]]
[[ "$(find "$OLYMPIADES_REPERTOIRE_SAUVEGARDES" -name '*.dump' | wc -l)" == 1 ]]
[[ -z "$(find "$OLYMPIADES_REPERTOIRE_SAUVEGARDES" -name '.sauvegarde-*' -print)" ]]
sauvegarder
[[ ! -e "$ancien" ]]
[[ "$(find "$OLYMPIADES_REPERTOIRE_SAUVEGARDES" -name '*.dump' | wc -l)" == 1 ]]
archive="$(find "$OLYMPIADES_REPERTOIRE_SAUVEGARDES" -name '*.dump' -print)"
[[ "$(cat "$archive")" == 'archive de test' ]]
[[ "$(stat -c '%a' "$archive")" == 600 ]]
printf 'OK : rotation, permissions, échec du dump, échec de la vérification et absence de fichier partiel.\n'
