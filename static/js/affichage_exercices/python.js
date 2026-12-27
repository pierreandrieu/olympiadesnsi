export function ajouterTesteurPython(container, codeParDefaut = "", reponseParDefaut = "",
    brouillon = null, lireCodeServeur = () => codeParDefaut, synchroniser = null) {
    const bloc = document.createElement("div");
    bloc.className = "testeur-python mt-3 p-2 border rounded bg-light";

    const titre = document.createElement("h5");
    titre.textContent = "Console Python";
    titre.style.textAlign = "center";
    bloc.appendChild(titre);

    const sousTitre = document.createElement("div");
    sousTitre.className = "alert alert-info my-3 py-2 px-3";
    sousTitre.style.fontSize = "0.95em";
    sousTitre.innerHTML =
        "<strong>Exécutez votre programme pour le mettre au point.</strong> " +
        "Avant de tester votre réponse, vérifiez que seule la réponse attendue apparaît en sortie. " +
        "Vous pouvez utiliser autant de <code>print()</code> que nécessaire pendant vos essais.";
    bloc.appendChild(sousTitre);

    const editorElement = document.createElement("textarea");
    bloc.appendChild(editorElement);

    const style = document.createElement('style');
    style.textContent = `
        .testeur-python .CodeMirror-gutters {
            width: 45px !important;
        }
        .testeur-python .CodeMirror-linenumber {
            padding: 0 5px 0 0 !important;
            text-align: right !important;
        }
        .testeur-python .CodeMirror-sizer {
            margin-left: 45px !important;
        }
        .testeur-python .CodeMirror-lines {
            padding-left: 4px !important;
        }
    `;
    document.head.appendChild(style);

    editorElement.className = "form-control font-monospace";
    editorElement.rows = 12;
    const editor = window.CodeMirror ? CodeMirror.fromTextArea(editorElement, {
        value: codeParDefaut,
        lineNumbers: true,
        mode: "python",
        theme: "default",
        indentUnit: 4,
        tabSize: 4,
        indentWithTabs: false,
        styleActiveLine: true,
        lineWrapping: true,
        viewportMargin: Infinity,
        extraKeys: {
            Tab: (cm) => {
                if (cm.somethingSelected()) {
                    cm.indentSelection("add");
                } else {
                    cm.replaceSelection("    ", "end");
                }
            },
            "Shift-Tab": (cm) => {
                cm.operation(() => {
                    const ranges = cm.listSelections();

                    for (const range of ranges) {
                        const from = range.from();
                        const to = range.to();

                        // Si aucune sélection
                        if (from.line === to.line && from.ch === to.ch) {
                            const line = cm.getLine(from.line);
                            const start = Math.max(0, from.ch - 4);
                            const beforeCursor = line.substring(start, from.ch);

                            // On retire jusqu'à 4 espaces ou une tab juste avant le curseur
                            const match = beforeCursor.match(/( {1,4}|\t)$/);
                            if (match) {
                                const len = match[0].length;
                                cm.replaceRange(
                                    "",
                                    {line: from.line, ch: from.ch - len},
                                    from
                                );
                            }
                        } else {
                            // Sélection sur plusieurs lignes : on désindente chaque ligne
                            const fromLine = from.line;
                            const toLine = to.line;

                            for (let i = fromLine; i <= toLine; i++) {
                                const line = cm.getLine(i);
                                const match = line.match(/^( {1,4}|\t)/);
                                if (match) {
                                    const len = match[0].length;
                                    cm.replaceRange(
                                        "",
                                        {line: i, ch: 0},
                                        {line: i, ch: len}
                                    );
                                }
                            }
                        }
                    }
                });
            }
        }
    }) : {
        getValue: () => editorElement.value,
        setValue: valeur => { editorElement.value = valeur; },
        refresh: () => {},
        on: (_, fonction) => editorElement.addEventListener("input", fonction),
        lineCount: () => editorElement.value.split("\n").length,
        addLineClass: () => null,
        removeLineClass: () => {},
        scrollIntoView: () => {},
    };

    const codeNettoye = codeParDefaut.replace(/\u200B/g, '');
    const brouillonExistant = brouillon?.lire();
    const restaureAutomatiquement = brouillonExistant &&
        brouillonExistant.reference === codeParDefaut &&
        brouillonExistant.code !== codeParDefaut;
    editor.setValue(restaureAutomatiquement ? brouillonExistant.code : codeNettoye);

    setTimeout(() => {
        editor.refresh();
    }, 100);

    const bouton = document.createElement("button");
    bouton.textContent = "Exécuter Python";
    bouton.className = "btn btn-secondary mb-2";
    bouton.style.display = "block";
    bouton.style.margin = "0 auto";
    bouton.style.marginTop = "10px";
    bloc.appendChild(bouton);

    const statutBrouillon = document.createElement("p");
    statutBrouillon.className = "small text-muted mb-2";
    statutBrouillon.setAttribute("role", "status");
    if (brouillon) bloc.appendChild(statutBrouillon);
    if (restaureAutomatiquement) {
        statutBrouillon.textContent = "Brouillon local restauré. Exécutez à nouveau le code avant de soumettre.";
    } else if (brouillonExistant && brouillonExistant.code !== codeParDefaut) {
        // Si le serveur a changé depuis le brouillon, aucun écrasement silencieux.
        const restaurer = document.createElement("button");
        restaurer.type = "button";
        restaurer.className = "btn btn-sm btn-outline-primary mb-2";
        restaurer.textContent = "Restaurer le brouillon de cet onglet";
        statutBrouillon.textContent = "Une autre version existe dans cet onglet.";
        restaurer.addEventListener("click", () => {
            editor.setValue(brouillonExistant.code);
            statutBrouillon.textContent = "Brouillon restauré. Exécutez à nouveau le code avant de soumettre.";
            restaurer.remove();
        });
        bloc.appendChild(restaurer);
    }

    const arreter = document.createElement("button");
    arreter.type = "button";
    arreter.textContent = "Interrompre";
    arreter.className = "btn btn-outline-secondary btn-sm mb-2";
    arreter.disabled = true;
    bloc.appendChild(arreter);

    const resultat = document.createElement("pre");
    resultat.className = "output-result py-2 px-3 bg-white border rounded";
    resultat.style.minHeight = "2em";
    resultat.textContent = restaureAutomatiquement ? "" : (reponseParDefaut || "");
    bloc.appendChild(resultat);

    const diagnostic = document.createElement("pre");
    diagnostic.className = "text-danger small";
    diagnostic.setAttribute("role", "status");
    diagnostic.style.whiteSpace = "pre-wrap";
    bloc.appendChild(diagnostic);

    let travailleur = null;
    let generation = 0;
    let delai = null;
    let ligneErreur = null;
    let codeExecute = codeNettoye;
    let executionValide = !restaureAutomatiquement && Boolean(reponseParDefaut);

    // Les données soumises ne dépendent plus du texte du diagnostic.
    bloc.lireCodePython = () => editor.getValue().replace(/\u200B/g, "");
    bloc.lireReponsePython = () => executionValide && codeExecute === bloc.lireCodePython()
        ? resultat.textContent.trim() : "";

    function terminer() {
        generation += 1;
        clearTimeout(delai);
        if (travailleur) travailleur.terminate();
        travailleur = null;
        bouton.disabled = false;
        arreter.disabled = true;
    }

    function effacerErreur() {
        if (ligneErreur !== null) editor.removeLineClass(ligneErreur, "background", "ligne-erreur-python");
        ligneErreur = null;
        diagnostic.textContent = "";
    }

    editor.on("change", () => {
        effacerErreur();
        executionValide = false;
        terminer();
        resultat.textContent = "";
    });

    bouton.type = "button";
    bouton.addEventListener("click", async () => {
        terminer();
        effacerErreur();
        executionValide = false;
        resultat.textContent = "";
        codeExecute = bloc.lireCodePython();
        let conserve = false;
        if (brouillon) {
            conserve = brouillon.conserver(codeExecute, lireCodeServeur());
            statutBrouillon.textContent = "";
        }
        bouton.disabled = true;
        arreter.disabled = false;
        const execution = generation;
        if (synchroniser) {
            const etat = await synchroniser(codeExecute);
            if (execution !== generation || !bloc.isConnected) return;
            if (etat === "ok" && brouillon && bloc.lireCodePython() === codeExecute) {
                brouillon.conserver(codeExecute, lireCodeServeur());
            }
            statutBrouillon.textContent = etat === "ok"
                ? ""
                : (conserve ? "Brouillon conservé dans cet onglet ; serveur indisponible ou version concurrente."
                    : "Brouillon non sauvegardé. Soumettez votre travail dès que possible.");
        }
        try {
            travailleur = new Worker(document.body.dataset.workerPython);
            travailleur.onmessage = ({data}) => {
                if (data.type === "sortie") {
                    if (resultat.textContent.length + data.texte.length > 65536) {
                        diagnostic.textContent = "Sortie trop volumineuse ; exécution interrompue.";
                        terminer();
                        return;
                    }
                    resultat.textContent += data.texte;
                } else if (data.type === "termine") {
                    executionValide = true;
                    if (!resultat.textContent) diagnostic.textContent = "Aucun affichage (utilisez print).";
                    terminer();
                } else if (data.type === "erreur") {
                    diagnostic.textContent = data.message;
                    if (Number.isInteger(data.ligne) && data.ligne > 0 && data.ligne <= editor.lineCount()) {
                        ligneErreur = editor.addLineClass(data.ligne - 1, "background", "ligne-erreur-python");
                        editor.scrollIntoView({line: data.ligne - 1, ch: 0});
                    }
                    terminer();
                }
            };
            travailleur.onerror = () => {
                diagnostic.textContent = "Impossible de démarrer la console Python. Rechargez la page.";
                terminer();
            };
            delai = setTimeout(() => {
                diagnostic.textContent = "Durée maximale d'exécution dépassée (30 secondes).";
                terminer();
            }, 30000);
            travailleur.postMessage({code: codeExecute});
        } catch (erreur) {
            diagnostic.textContent = "Console Python indisponible : " + erreur.message;
            terminer();
        }
    });
    arreter.addEventListener("click", () => {
        terminer();
        diagnostic.textContent = "Exécution interrompue.";
    });
    // En changeant d'exercice, on libère le moteur et ses ressources.
    const observateur = new MutationObserver(() => {
        if (!bloc.isConnected) {
            terminer();
            observateur.disconnect();
        }
    });
    container.appendChild(bloc);
    observateur.observe(document.body, {childList: true, subtree: true});
}
