#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../static"
manquant=0
for fichier in vendor/bootstrap/bootstrap.min.css vendor/bootstrap/bootstrap.bundle.min.js \
    vendor/fontawesome/css/all.min.css vendor/fontawesome/webfonts/fa-solid-900.woff2 \
    vendor/jquery/jquery.min.js vendor/datatables/dataTables.min.js vendor/datatables/dataTables.dataTables.min.css \
    vendor/highlight/highlight.min.js vendor/highlight/default.min.css \
    vendor/mathjax/es5/tex-mml-chtml.js vendor/mathjax/es5/ui/safe.js \
    vendor/codemirror/codemirror.js vendor/codemirror/python.js vendor/codemirror/codemirror.css \
    vendor/quill/quill.js vendor/quill/quill.snow.css vendor/quill/purify.min.js \
    js/skulpt/skulpt.es5.min.js js/skulpt/skulpt-stdlib.js \
    js/affichage_exercices/main.compat.js js/affichage_exercices/skulpt_worker.compat.js; do
    if [[ ! -s "$fichier" ]]; then echo "Manquant : static/$fichier" >&2; manquant=1; fi
done
exit "$manquant"
