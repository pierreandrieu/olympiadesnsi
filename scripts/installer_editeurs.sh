#!/usr/bin/env bash
# Installation locale de bibliothèques versionnées ; aucun appel CDN au navigateur.
set -euo pipefail
racine="$(cd "$(dirname "$0")/.." && pwd)"
travail="$(mktemp -d)"
trap 'rm -rf "$travail"' EXIT
cd "$travail"
npm pack --silent quill@2.0.3
npm pack --silent dompurify@3.5.2
mkdir quill purify
tar -xzf quill-2.0.3.tgz -C quill
tar -xzf dompurify-3.5.2.tgz -C purify
destination="$racine/static/vendor/quill"
mkdir -p "$destination"
cp quill/package/dist/quill.js quill/package/dist/quill.snow.css "$destination/"
cp purify/package/dist/purify.min.js "$destination/"
for paquet in quill purify; do
    find "$paquet/package" -maxdepth 1 -iname 'license*' -exec cp {} "$destination/LICENSE-$paquet" \;
done
if [[ "${1:-}" == "--pyodide" ]]; then
    npm pack --silent pyodide@0.27.7
    mkdir pyodide
    tar -xzf pyodide-0.27.7.tgz -C pyodide
    destination="$racine/static/console_annale/pyodide"
    mkdir -p "$destination"
    for fichier in pyodide.js pyodide.asm.js pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
        cp "pyodide/package/$fichier" "$destination/"
    done
    bash "$racine/scripts/installer_editeur_console.sh"
    # Conserver les notices de licence incluses dans le paquet.
    find pyodide/package -maxdepth 1 -iname 'license*' -exec cp {} "$destination/" \;
fi
