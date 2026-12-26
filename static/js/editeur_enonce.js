document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-editeur-enonce]").forEach(zone => {
        const source = zone.querySelector("textarea");
        const visuel = zone.querySelector("[data-visuel]");
        const zoneSource = zone.querySelector("[data-source]");
        const bouton = zone.querySelector("[data-basculer]");
        const cadre = zone.querySelector("[data-cadre]");
        let quill = null;
        let modeVisuel = false;
        let modifie = false;
        const nettoyer = html => window.DOMPurify.sanitize(html, {
            USE_PROFILES: {html: true},
            FORBID_TAGS: ["img", "iframe", "form", "style", "input", "button"],
        });

        function synchroniser() {
            if (modeVisuel && modifie) {
                source.value = quill.getText().trim() ? quill.getSemanticHTML() : "";
            }
        }
        function afficherSource() {
            synchroniser();
            modeVisuel = false;
            zoneSource.classList.remove("d-none");
            visuel.classList.add("d-none");
            bouton.textContent = "Éditeur visuel";
        }
        function afficherVisuel() {
            if (!quill) {
                quill = new Quill(zone.querySelector("[data-zone-texte]"), {
                    theme: "snow",
                    formats: ["header", "bold", "italic", "underline", "strike", "list",
                        "align", "code", "code-block", "script", "blockquote", "link"],
                    modules: {toolbar: [
                        [{header: [3, 4, false]}], ["bold", "italic", "underline", "strike"],
                        [{list: "ordered"}, {list: "bullet"}], [{align: []}],
                        ["code", "code-block", "blockquote"], [{script: "sub"}, {script: "super"}],
                        ["link", "clean"]
                    ]}
                });
                quill.root.setAttribute("aria-label", "Énoncé de l'exercice");
                quill.on("text-change", (_, __, origine) => {
                    if (origine === "user") { modifie = true; synchroniser(); }
                });
            }
            quill.clipboard.dangerouslyPasteHTML(nettoyer(source.value), "silent");
            modifie = false;
            modeVisuel = true;
            zoneSource.classList.add("d-none");
            visuel.classList.remove("d-none");
            bouton.textContent = "Source HTML";
        }
        if (window.Quill && window.DOMPurify) {
            bouton.classList.remove("d-none");
            zone.querySelector("[data-avertissement]").classList.remove("d-none");
            bouton.addEventListener("click", () => {
                if (modeVisuel) afficherSource();
                else if (!source.value.trim() || confirm("Le mode visuel peut simplifier les tableaux et styles personnalisés si vous modifiez le texte. Continuer ?")) afficherVisuel();
            });
            if (!source.value.trim()) afficherVisuel();
        }

        function insererHTML(html) {
            afficherSource();
            const debut = source.selectionStart;
            const fin = source.selectionEnd;
            source.setRangeText(html, debut, fin, "end");
            source.focus();
        }
        zone.querySelector("[data-inserer-exemple]").addEventListener("click", () => {
            synchroniser();
            if (source.value.trim() && !confirm("Remplacer l'énoncé actuel par cet exemple ?")) return;
            afficherSource();
            source.value = zone.querySelector("[data-exemple]").innerHTML.trim();
            source.focus();
        });
        zone.querySelector("[data-tableau]").addEventListener("click", () => insererHTML(
            "<table><thead><tr><th>Entrée</th><th>Sortie</th></tr></thead><tbody><tr><td>...</td><td>...</td></tr></tbody></table>"
        ));
        zone.querySelector("[data-encadre]").addEventListener("change", evenement => {
            const choix = evenement.target;
            const libelles = {consigne: "Consigne", exemple: "Exemple", remarque: "Remarque", reponse: "Réponse attendue"};
            if (Object.hasOwn(libelles, choix.value)) {
                insererHTML(`<div class="enonce-${choix.value}"><strong>${libelles[choix.value]} :</strong> …</div>`);
            }
            choix.value = "";
        });
        zone.querySelector("[data-formule]").addEventListener("click", () => {
            const formule = prompt("Formule LaTeX (sans délimiteurs) :", "x^2 + y^2");
            if (formule === null) return;
            // Une formule est du texte, jamais un fragment HTML.
            const texte = document.createElement("span");
            texte.textContent = "$" + formule + "$";
            insererHTML(texte.innerHTML);
        });
        zone.querySelector("[data-apercu]").addEventListener("click", () => {
            synchroniser();
            if (!window.DOMPurify) {
                alert("L'aperçu nécessite les fichiers locaux de l'éditeur.");
                return;
            }
            const html = nettoyer(source.value);
            // Cadre sans scripts, sans réseau, sans accès à la page d'édition.
            cadre.srcdoc = '<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><style>body{font:16px/1.55 Arial,sans-serif;color:#263547;padding:12px}h2,h3,h4{font-size:1.12rem}table{border-collapse:collapse}td,th{border:1px solid #bbc8d5;padding:6px}th,pre,code{background:#edf2f7}pre{white-space:pre-wrap} .enonce-consigne,.enonce-exemple,.enonce-reponse,.enonce-remarque{background:#f1f5f9;border-left:3px solid #42658c;padding:8px;margin:8px 0}</style>' + html;
            cadre.classList.remove("d-none");
        });
        source.closest("form").addEventListener("submit", synchroniser);
    });
});
