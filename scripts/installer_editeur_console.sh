#!/usr/bin/env bash
# Installer uniquement CodeMirror pour la console Pyodide autonome.
set -euo pipefail
racine="$(cd "$(dirname "$0")/.." && pwd)"
travail="$(mktemp -d)"
trap 'rm -rf "$travail"' EXIT
cd "$travail"
npm pack --silent codemirror@5.65.16
tar -xzf codemirror-5.65.16.tgz
destination="$racine/static/console_annale/codemirror"
mkdir -p "$destination"
cp package/lib/codemirror.js package/lib/codemirror.css package/mode/python/python.js "$destination/"
cp package/LICENSE "$destination/"
