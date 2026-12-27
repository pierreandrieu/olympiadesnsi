#!/usr/bin/env bash
# À exécuter sur un poste de construction autorisé à accéder au registre npm, pas dans le navigateur élève.
set -euo pipefail
racine="$(cd "$(dirname "$0")/.." && pwd)"
travail="$(mktemp -d)"
trap 'rm -rf "$travail"' EXIT
command -v npm >/dev/null || { echo "npm est nécessaire sur le poste de construction." >&2; exit 1; }
npm install --prefix "$travail" --no-save --no-audit --no-fund \
    bootstrap@5.3.2 @fortawesome/fontawesome-free@6.5.1 jquery@3.5.1 \
    datatables.net@2.0.3 datatables.net-dt@2.0.3 @highlightjs/cdn-assets@11.9.0 \
    mathjax@3.2.0 codemirror@5.65.16 esbuild@0.25.0
paquets="$travail/node_modules"
destination="$racine/static/vendor"
mkdir -p "$destination"/{bootstrap,fontawesome,jquery,datatables,highlight,mathjax,codemirror}
cp "$paquets/bootstrap/dist/css/bootstrap.min.css" "$destination/bootstrap/"
cp "$paquets/bootstrap/dist/js/bootstrap.bundle.min.js" "$destination/bootstrap/"
cp -R "$paquets/@fortawesome/fontawesome-free/css" "$paquets/@fortawesome/fontawesome-free/webfonts" "$destination/fontawesome/"
cp "$paquets/jquery/dist/jquery.min.js" "$destination/jquery/"
cp "$paquets/datatables.net/js/dataTables.min.js" "$paquets/datatables.net-dt/css/dataTables.dataTables.min.css" "$destination/datatables/"
cp "$paquets/@highlightjs/cdn-assets/highlight.min.js" "$destination/highlight/"
cp "$paquets/@highlightjs/cdn-assets/styles/default.min.css" "$destination/highlight/"
cp -R "$paquets/mathjax/es5" "$destination/mathjax/"
cp "$paquets/codemirror/lib/codemirror.js" "$paquets/codemirror/lib/codemirror.css" "$paquets/codemirror/mode/python/python.js" "$destination/codemirror/"
for paire in "bootstrap:bootstrap" "@fortawesome/fontawesome-free:fontawesome" "jquery:jquery" "datatables.net:datatables" "datatables.net-dt:datatables" "@highlightjs/cdn-assets:highlight" "mathjax:mathjax" "codemirror:codemirror"; do
    paquet="${paire%:*}"; dossier="${paire#*:}"
    find "$paquets/$paquet" -maxdepth 1 -iname 'license*' -type f -exec cp {} "$destination/$dossier/LICENSE-${paquet##*/}" \;
done
base="$racine/static/js/affichage_exercices"
"$paquets/.bin/esbuild" "$base/main.js" --bundle --format=iife --target=chrome80,edge80,firefox78 --outfile="$base/main.compat.js"
"$paquets/.bin/esbuild" "$base/skulpt_worker.js" --bundle --format=iife --target=chrome80,edge80,firefox78 --outfile="$base/skulpt_worker.compat.js"
