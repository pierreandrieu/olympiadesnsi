#!/usr/bin/env bash
# Simulation du calendrier : aucune base ni horloge système modifiée.
set -euo pipefail
racine="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
travail=$(mktemp -d)
trap 'rm -rf -- "$travail"' EXIT
mkdir "$travail/scripts" "$travail/bin"
cp "$racine/scripts/sauvegarde_planifiee.sh" "$travail/scripts/"
cat > "$travail/scripts/sauvegarder_base.sh" <<'MOCK'
echo COPIE
MOCK
cat > "$travail/bin/date" <<'MOCK'
case "$*" in
    +%F) echo "$JOUR_TEST";;
    +%H) echo "$HEURE_TEST";;
    *) exec /bin/date "$@";;
esac
MOCK
chmod +x "$travail/bin/date"
export PATH="$travail/bin:$PATH"
unset OLYMPIADES_CONCOURS_DEBUT OLYMPIADES_CONCOURS_FIN
planifier() { bash "$travail/scripts/sauvegarde_planifiee.sh"; }
export JOUR_TEST=2027-04-20 HEURE_TEST=12
[[ -z "$(planifier)" ]]
HEURE_TEST=03
[[ "$(planifier)" == COPIE ]]
export OLYMPIADES_CONCOURS_DEBUT=2027-04-21 OLYMPIADES_CONCOURS_FIN=2027-04-23
HEURE_TEST=12
[[ -z "$(planifier)" ]]
for JOUR_TEST in 2027-04-21 2027-04-22 2027-04-23; do
    [[ "$(planifier)" == COPIE ]]
done
JOUR_TEST=2027-04-24
[[ -z "$(planifier)" ]]
if OLYMPIADES_CONCOURS_FIN=2027-04-31 planifier; then exit 1; fi
if OLYMPIADES_CONCOURS_FIN=2027-04-20 planifier; then exit 1; fi
echo 'OK : sauvegarde quotidienne, période horaire inclusive et dates invalides.'
