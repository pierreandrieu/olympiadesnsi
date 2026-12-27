#!/usr/bin/env bash
# Appelé chaque heure par cron ; une copie par jour hors concours.
set -euo pipefail
export TZ=Europe/Paris
racine="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
jour=$(date +%F)
heure=$(date +%H)
debut=${OLYMPIADES_CONCOURS_DEBUT:-}
fin=${OLYMPIADES_CONCOURS_FIN:-}

if [[ -n "$debut" || -n "$fin" ]]; then
    # Les deux dates sont nécessaires et doivent être valides.
    for valeur in "$debut" "$fin"; do
        if [[ ! "$valeur" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] ||
           [[ "$(date -d "$valeur" +%F 2>/dev/null)" != "$valeur" ]]; then
            echo "Dates du concours invalides (format AAAA-MM-JJ)." >&2
            exit 1
        fi
    done
    if [[ "$debut" > "$fin" ]]; then
        echo "La date de début est postérieure à la date de fin." >&2
        exit 1
    fi
    if [[ ! "$jour" < "$debut" && ! "$jour" > "$fin" ]]; then
        exec bash "$racine/scripts/sauvegarder_base.sh"
    fi
fi
if [[ "$heure" == 03 ]]; then
    exec bash "$racine/scripts/sauvegarder_base.sh"
fi
