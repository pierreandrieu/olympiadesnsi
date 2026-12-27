(() => {
  // static/js/affichage_exercices/indicateur_etat.js
  function initIndicateursEtat(exercises, idIndicateur) {
    const etatExercicesContainer = document.getElementById(idIndicateur);
    if (!etatExercicesContainer) return;
    etatExercicesContainer.replaceChildren();
    exercises.forEach((exercise) => {
      var _a;
      const indicateur = document.createElement("span");
      if (exercise.retour_en_direct) {
        if (exercise.reponse_jeu_de_test_enregistree === "" || exercise.reponse_jeu_de_test_enregistree === null) {
          indicateur.className = "indic-exo-non-soumis fa-regular fa-circle-question fa-lg";
        } else {
          if (exercise.reponse_valide) {
            if (!exercise.code_requis || ((_a = exercise.code_enregistre) == null ? void 0 : _a.trim().length) > 0) {
              indicateur.className = "indic-exo-valide fa-regular fa-circle-check fa-lg";
            } else {
              indicateur.className = "indic-exo-code-manquant fa-regular fa-pencil fa-lg";
            }
          } else {
            indicateur.className = "indic-exo-invalide fa-regular fa-circle-xmark fa-lg";
          }
        }
      } else {
        indicateur.className = "indic-exo-non-soumis fa-regular fa-circle-question fa-lg";
      }
      indicateur.id = `${idIndicateur}-${exercise.id}`;
      etatExercicesContainer.appendChild(indicateur);
    });
  }
  function indicateurExoCourant(exoCourantId, exercises, idIndicateur) {
    let i = 0;
    exercises.forEach((exercise) => {
      i += 1;
      let exo = document.getElementById(`${idIndicateur}-${exercise.id}`);
      if (!exo) return;
      exo.classList.remove("fa-solid");
      exo.classList.remove("fa-2xl");
      exo.classList.add("fa-regular");
      exo.classList.add("fa-lg");
    });
    let exoCourant = document.getElementById(`${idIndicateur}-${exoCourantId}`);
    if (!exoCourant) return;
    exoCourant.classList.remove("fa-regular");
    exoCourant.classList.remove("fa-lg");
    exoCourant.classList.add("fa-solid");
    exoCourant.classList.add("fa-2xl");
  }
  function mettreAJourIndicateur(exerciseId, isSuccess, idIndicateur, codeRempli, codeRequis) {
    const indicateur = document.getElementById(`${idIndicateur}-${exerciseId}`);
    if (!indicateur) return;
    indicateur.classList.remove(
      "indic-exo-non-soumis",
      "fa-circle-question",
      "indic-exo-invalide",
      "indic-exo-code-manquant",
      "fa-circle-xmark",
      "indic-exo-valide",
      "fa-circle-check",
      "fa-pencil"
    );
    if (isSuccess) {
      if (!codeRequis || codeRempli) {
        indicateur.classList.add("indic-exo-valide", "fa-circle-check");
        indicateur.setAttribute("title", "F\xE9licitations, vous avez trouv\xE9 la bonne r\xE9ponse \xE0 votre jeu de test !");
      } else {
        indicateur.classList.add("indic-exo-code-manquant", "fa-pencil");
        indicateur.setAttribute("title", "Code manquant : n\u2019oubliez pas de soumettre votre code pour cet exercice.");
      }
    } else {
      indicateur.classList.add("indic-exo-invalide", "fa-circle-xmark");
      indicateur.setAttribute("title", "Vous n'avez pas encore trouv\xE9 la bonne r\xE9ponse \xE0 votre jeu de test.");
    }
  }
  function initIndicateursEtats(exercises) {
    initIndicateursEtat(exercises, "etat-exercices");
    initIndicateursEtat(exercises, "etat-exercices2");
  }
  function indicateurExoCourants(exoCourantId, exercises) {
    indicateurExoCourant(exoCourantId, exercises, "etat-exercices");
    indicateurExoCourant(exoCourantId, exercises, "etat-exercices2");
  }
  function mettreAJourIndicateurs(exerciseId, isSuccess, codeRempli, codeRequis) {
    mettreAJourIndicateur(exerciseId, isSuccess, "etat-exercices", codeRempli, codeRequis);
    mettreAJourIndicateur(exerciseId, isSuccess, "etat-exercices2", codeRempli, codeRequis);
  }

  // static/js/affichage_exercices/navigation_exercices.js
  var currentExerciseIndex = 0;
  function nextExercise(exercices) {
    if (currentExerciseIndex >= exercices.length - 1) return;
    currentExerciseIndex++;
    indicateurExoCourants(exercices[currentExerciseIndex].id, exercices);
  }
  function prevExercise(exercices) {
    if (currentExerciseIndex > 0) {
      currentExerciseIndex--;
      indicateurExoCourants(exercices[currentExerciseIndex].id, exercices);
    }
  }

  // static/js/affichage_exercices/render_latex.js
  var fileRendus = Promise.resolve();
  function renderLatex(latex, container) {
    const latexContainer = document.createElement("div");
    latexContainer.className = "latex-content enonce-nsi";
    latexContainer.innerHTML = latex;
    container.appendChild(latexContainer);
    fileRendus = fileRendus.then(async () => {
      var _a, _b, _c, _d;
      let pret = true;
      if (window.mathJaxPret) {
        pret = await window.mathJaxPret;
        if (!pret && typeof ((_a = window.MathJax) == null ? void 0 : _a.typesetPromise) === "function") {
          const resultat = await Promise.race([
            Promise.resolve((_b = window.MathJax.startup) == null ? void 0 : _b.promise).then(() => true),
            new Promise((resolve) => setTimeout(() => resolve(false), 500))
          ]);
          pret = resultat;
        }
      } else if ((_d = (_c = window.MathJax) == null ? void 0 : _c.startup) == null ? void 0 : _d.promise) {
        await window.MathJax.startup.promise;
      }
      if (!latexContainer.isConnected) return;
      const moteur = window.MathJax;
      if (!pret || typeof (moteur == null ? void 0 : moteur.typesetPromise) !== "function") {
        console.warn("MathJax indisponible : les expressions LaTeX restent lisibles en texte.");
        return;
      }
      await moteur.typesetPromise([latexContainer]);
    }).catch((erreur) => {
      console.warn("Rendu LaTeX indisponible ; l\u2019\xE9nonc\xE9 reste affich\xE9.", erreur);
    });
    return fileRendus;
  }

  // static/js/affichage_exercices/bouton_submit.js
  function desactiveBoutonSoumission(exerciceId) {
    let submissionButton = document.getElementById(`btn-submit-participant-${exerciceId}`);
    if (submissionButton) {
      submissionButton.disabled = true;
    }
  }
  function activeBoutonSoumission(exerciceId) {
    let submissionButton = document.getElementById(`btn-submit-participant-${exerciceId}`);
    if (submissionButton) {
      submissionButton.disabled = false;
    }
  }

  // static/js/affichage_exercices/cookies.js
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  // static/js/affichage_exercices/python.js
  function ajouterTesteurPython(container, codeParDefaut = "", reponseParDefaut = "", brouillon = null, lireCodeServeur = () => codeParDefaut, synchroniser = null) {
    const bloc = document.createElement("div");
    bloc.className = "testeur-python mt-3 p-2 border rounded bg-light";
    const titre = document.createElement("h5");
    titre.textContent = "Console Python";
    titre.style.textAlign = "center";
    bloc.appendChild(titre);
    const sousTitre = document.createElement("div");
    sousTitre.className = "alert alert-info my-3 py-2 px-3";
    sousTitre.style.fontSize = "0.95em";
    sousTitre.innerHTML = "<strong>Ex\xE9cutez votre programme pour le mettre au point.</strong> Avant de tester votre r\xE9ponse, v\xE9rifiez que seule la r\xE9ponse attendue appara\xEEt en sortie. Vous pouvez utiliser autant de <code>print()</code> que n\xE9cessaire pendant vos essais.";
    bloc.appendChild(sousTitre);
    const editorElement = document.createElement("textarea");
    bloc.appendChild(editorElement);
    const style = document.createElement("style");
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
              if (from.line === to.line && from.ch === to.ch) {
                const line = cm.getLine(from.line);
                const start = Math.max(0, from.ch - 4);
                const beforeCursor = line.substring(start, from.ch);
                const match = beforeCursor.match(/( {1,4}|\t)$/);
                if (match) {
                  const len = match[0].length;
                  cm.replaceRange(
                    "",
                    { line: from.line, ch: from.ch - len },
                    from
                  );
                }
              } else {
                const fromLine = from.line;
                const toLine = to.line;
                for (let i = fromLine; i <= toLine; i++) {
                  const line = cm.getLine(i);
                  const match = line.match(/^( {1,4}|\t)/);
                  if (match) {
                    const len = match[0].length;
                    cm.replaceRange(
                      "",
                      { line: i, ch: 0 },
                      { line: i, ch: len }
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
      setValue: (valeur) => {
        editorElement.value = valeur;
      },
      refresh: () => {
      },
      on: (_, fonction) => editorElement.addEventListener("input", fonction),
      lineCount: () => editorElement.value.split("\n").length,
      addLineClass: () => null,
      removeLineClass: () => {
      },
      scrollIntoView: () => {
      }
    };
    const codeNettoye = codeParDefaut.replace(/\u200B/g, "");
    const brouillonExistant = brouillon == null ? void 0 : brouillon.lire();
    const restaureAutomatiquement = brouillonExistant && brouillonExistant.reference === codeParDefaut && brouillonExistant.code !== codeParDefaut;
    editor.setValue(restaureAutomatiquement ? brouillonExistant.code : codeNettoye);
    setTimeout(() => {
      editor.refresh();
    }, 100);
    const bouton = document.createElement("button");
    bouton.textContent = "Ex\xE9cuter Python";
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
      statutBrouillon.textContent = "Brouillon local restaur\xE9. Ex\xE9cutez \xE0 nouveau le code avant de soumettre.";
    } else if (brouillonExistant && brouillonExistant.code !== codeParDefaut) {
      const restaurer = document.createElement("button");
      restaurer.type = "button";
      restaurer.className = "btn btn-sm btn-outline-primary mb-2";
      restaurer.textContent = "Restaurer le brouillon de cet onglet";
      statutBrouillon.textContent = "Une autre version existe dans cet onglet.";
      restaurer.addEventListener("click", () => {
        editor.setValue(brouillonExistant.code);
        statutBrouillon.textContent = "Brouillon restaur\xE9. Ex\xE9cutez \xE0 nouveau le code avant de soumettre.";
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
    resultat.textContent = restaureAutomatiquement ? "" : reponseParDefaut || "";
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
    bloc.lireCodePython = () => editor.getValue().replace(/\u200B/g, "");
    bloc.lireReponsePython = () => executionValide && codeExecute === bloc.lireCodePython() ? resultat.textContent.trim() : "";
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
        statutBrouillon.textContent = etat === "ok" ? "" : conserve ? "Brouillon conserv\xE9 dans cet onglet ; serveur indisponible ou version concurrente." : "Brouillon non sauvegard\xE9. Soumettez votre travail d\xE8s que possible.";
      }
      try {
        travailleur = new Worker(document.body.dataset.workerPython);
        travailleur.onmessage = ({ data }) => {
          if (data.type === "sortie") {
            if (resultat.textContent.length + data.texte.length > 65536) {
              diagnostic.textContent = "Sortie trop volumineuse ; ex\xE9cution interrompue.";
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
              editor.scrollIntoView({ line: data.ligne - 1, ch: 0 });
            }
            terminer();
          }
        };
        travailleur.onerror = () => {
          diagnostic.textContent = "Impossible de d\xE9marrer la console Python. Rechargez la page.";
          terminer();
        };
        delai = setTimeout(() => {
          diagnostic.textContent = "Dur\xE9e maximale d'ex\xE9cution d\xE9pass\xE9e (30 secondes).";
          terminer();
        }, 3e4);
        travailleur.postMessage({ code: codeExecute });
      } catch (erreur) {
        diagnostic.textContent = "Console Python indisponible : " + erreur.message;
        terminer();
      }
    });
    arreter.addEventListener("click", () => {
      terminer();
      diagnostic.textContent = "Ex\xE9cution interrompue.";
    });
    const observateur = new MutationObserver(() => {
      if (!bloc.isConnected) {
        terminer();
        observateur.disconnect();
      }
    });
    container.appendChild(bloc);
    observateur.observe(document.body, { childList: true, subtree: true });
  }

  // static/js/affichage_exercices/brouillon_python.js
  function ouvrirBrouillonPython(cle, stockage) {
    return {
      lire() {
        try {
          const brouillon = JSON.parse(stockage.getItem(cle));
          if (brouillon && typeof brouillon.code === "string" && typeof brouillon.reference === "string") return brouillon;
        } catch (_) {
        }
        return null;
      },
      conserver(code, reference) {
        try {
          if (code === reference) stockage.removeItem(cle);
          else stockage.setItem(cle, JSON.stringify({ code, reference }));
          return true;
        } catch (_) {
          return false;
        }
      },
      apresSoumission(code) {
        var _a;
        try {
          if (((_a = this.lire()) == null ? void 0 : _a.code) === code) stockage.removeItem(cle);
        } catch (_) {
        }
      }
    };
  }
  function brouillonPourExercice(exerciceId) {
    const { lectureSeule, brouillonEquipe, brouillonEpreuve } = document.body.dataset;
    if (lectureSeule === "true" || !brouillonEquipe || !brouillonEpreuve) return null;
    const cle = `olympiades:brouillon-python:v1:${brouillonEquipe}:${brouillonEpreuve}:${exerciceId}`;
    try {
      return ouvrirBrouillonPython(cle, window.sessionStorage);
    } catch (_) {
      return ouvrirBrouillonPython(cle, null);
    }
  }

  // static/js/affichage_exercices/brouillon_serveur.js
  async function synchroniserBrouillon(exercice, code) {
    const reference = exercice.code_brouillon ?? exercice.code_enregistre ?? "";
    if (code === reference) return "ok";
    const url = document.body.dataset.urlBrouillon;
    if (!url) return "indisponible";
    let delai;
    try {
      const controleur = typeof AbortController === "function" ? new AbortController() : null;
      const reponse = await Promise.race([
        fetch(url, {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
          body: JSON.stringify({
            exercice_id: exercice.id,
            code,
            revision: exercice.revision_brouillon ?? 0
          }),
          ...controleur ? { signal: controleur.signal } : {}
        }).then(async (resultat) => resultat.ok ? await resultat.json() : null),
        new Promise((resolve) => {
          delai = setTimeout(() => {
            resolve(null);
            if (controleur) controleur.abort();
          }, 2500);
        })
      ]);
      if (!reponse || !reponse.success || !Number.isInteger(reponse.revision)) return "indisponible";
      if (reponse.revision >= (exercice.revision_brouillon ?? 0)) {
        exercice.revision_brouillon = reponse.revision;
        exercice.code_brouillon = code;
      }
      return "ok";
    } catch (_) {
      return "indisponible";
    } finally {
      clearTimeout(delai);
    }
  }

  // static/js/affichage_exercices/exercice_programmation.js
  function creerElementsExercice(exercice, container, lectureSeule = false) {
    var _a, _b;
    container.innerHTML = "";
    const titleElement = document.createElement("h2");
    titleElement.textContent = exercice.titre;
    titleElement.style.textAlign = "center";
    titleElement.style.marginBottom = "2rem";
    container.appendChild(titleElement);
    if ((_a = exercice.enonce) == null ? void 0 : _a.trim()) {
      const enonceElement = document.createElement("div");
      renderLatex(exercice.enonce, enonceElement);
      enonceElement.style.marginBottom = "10px";
      container.appendChild(enonceElement);
    }
    if ((_b = exercice.enonce_code) == null ? void 0 : _b.trim()) {
      const introCodeP = document.createElement("p");
      introCodeP.textContent = "Le code ci-dessous vous est fourni :";
      container.appendChild(introCodeP);
      const copyButtonContainer = document.createElement("div");
      const copyButton = document.createElement("button");
      copyButton.textContent = "Copier le code fourni";
      copyButton.className = "copy-code-button";
      copyButtonContainer.appendChild(copyButton);
      container.appendChild(copyButtonContainer);
      const codeElement = document.createElement("pre");
      codeElement.className = "pre-scrollable";
      const codeContent = document.createElement("code");
      codeContent.className = "language-python";
      codeContent.textContent = exercice.enonce_code;
      codeElement.appendChild(codeContent);
      container.appendChild(codeElement);
      copyButton.addEventListener("click", function() {
        const textToCopy = exercice.enonce_code.replace(/\n\n/g, "\n");
        Promise.resolve().then(() => navigator.clipboard.writeText(textToCopy)).then(() => {
          copyButton.textContent = "Copi\xE9!";
          setTimeout(() => copyButton.textContent = "Copier", 2e3);
        }).catch((err) => {
          console.error("Erreur lors de la copie du texte: ", err);
        });
      });
    }
    const utiliseConsolePython = exercice.code_a_soumettre === "python";
    if (exercice.avec_jeu_de_test) {
      const jeuDeTestContainer = document.createElement("div");
      jeuDeTestContainer.className = "jeu-de-test-container";
      const label = document.createElement("p");
      label.textContent = "Votre jeu de test :";
      jeuDeTestContainer.appendChild(label);
      const copyButton = document.createElement("button");
      copyButton.textContent = "Copier le jeu de test";
      copyButton.className = "copy-test-button";
      jeuDeTestContainer.appendChild(copyButton);
      copyButton.addEventListener("click", function() {
        Promise.resolve().then(() => navigator.clipboard.writeText(exercice.instance_de_test)).then(() => {
          copyButton.textContent = "Copi\xE9!";
          setTimeout(() => copyButton.textContent = "Copier le jeu de test", 2e3);
        }).catch((err) => {
          console.error("Erreur lors de la copie du texte: ", err);
        });
      });
      const jeuDeTestInstance = document.createElement("pre");
      jeuDeTestInstance.className = "jeu-de-test-instance pre-scrollable";
      jeuDeTestInstance.tabIndex = 0;
      jeuDeTestInstance.setAttribute("aria-label", "Jeu de test, zone d\xE9filante");
      jeuDeTestInstance.textContent = exercice.instance_de_test;
      jeuDeTestContainer.appendChild(jeuDeTestInstance);
      container.appendChild(jeuDeTestContainer);
      if (!utiliseConsolePython) {
        const responseContainer = document.createElement("div");
        responseContainer.className = "instance-response-container";
        const reponseLabel = document.createElement("p");
        reponseLabel.textContent = "La solution du jeu de test :";
        responseContainer.appendChild(reponseLabel);
        const textareaReponse = document.createElement("textarea");
        textareaReponse.id = `instance-response-${exercice.id}`;
        textareaReponse.placeholder = "Votre r\xE9ponse ici";
        textareaReponse.rows = 3;
        textareaReponse.className = "form-control";
        textareaReponse.value = exercice.reponse_jeu_de_test_enregistree || "";
        textareaReponse.addEventListener("keydown", function(e) {
          if (e.key === "Tab") {
            e.preventDefault();
            const start = this.selectionStart;
            const end = this.selectionEnd;
            const value = this.value;
            const before = value.substring(0, start);
            const selection = value.substring(start, end);
            const after = value.substring(end);
            const lines = selection.split("\n");
            if (e.shiftKey) {
              const updatedLines = lines.map((line) => line.replace(/^ {1,4}/, ""));
              const newText = updatedLines.join("\n");
              this.value = before + newText + after;
              this.selectionStart = start;
              this.selectionEnd = start + newText.length;
            } else {
              const updatedLines = lines.map((line) => "    " + line);
              const newText = updatedLines.join("\n");
              this.value = before + newText + after;
              this.selectionStart = start;
              this.selectionEnd = start + newText.length;
            }
          }
        });
        responseContainer.appendChild(textareaReponse);
        container.appendChild(responseContainer);
      }
    }
    if (utiliseConsolePython) {
      const consoleWrapper = document.createElement("div");
      consoleWrapper.id = `console-python-${exercice.id}`;
      container.appendChild(consoleWrapper);
      const code = exercice.code_brouillon ?? exercice.code_enregistre ?? "";
      ajouterTesteurPython(
        consoleWrapper,
        code,
        code === (exercice.code_enregistre || "") ? exercice.reponse_jeu_de_test_enregistree || "" : "",
        lectureSeule ? null : brouillonPourExercice(exercice.id),
        () => exercice.code_brouillon ?? exercice.code_enregistre ?? "",
        lectureSeule ? null : (code2) => synchroniserBrouillon(exercice, code2)
      );
    }
    if (exercice.reponse_attendue) {
      const bloc = document.createElement("div");
      bloc.className = "reponse-attendue-container";
      const label = document.createElement("p");
      label.textContent = "R\xE9ponse attendue :";
      const contenu = document.createElement("pre");
      contenu.className = "reponse-attendue-instance pre-scrollable";
      contenu.textContent = exercice.reponse_attendue;
      bloc.appendChild(label);
      bloc.appendChild(contenu);
      container.appendChild(bloc);
    }
    if (exercice.code_a_soumettre === "autre") {
      const codeContainer = document.createElement("div");
      codeContainer.className = "code-submission-container";
      const label = document.createElement("p");
      label.textContent = "Ins\xE9rez ici votre code :";
      codeContainer.appendChild(label);
      const textarea = document.createElement("textarea");
      textarea.id = `code-submission-${exercice.id}`;
      textarea.placeholder = "Votre code ici";
      textarea.textContent = exercice.code_enregistre || "";
      codeContainer.appendChild(textarea);
      container.appendChild(codeContainer);
    }
    if (exercice.nb_soumissions_restantes > 0) {
      const btnContainer = document.createElement("div");
      btnContainer.style.textAlign = "center";
      const btn = document.createElement("button");
      btn.id = `btn-submit-participant-${exercice.id}`;
      btn.className = "btn nav-btn";
      btn.textContent = libelleSoumission(exercice);
      if (lectureSeule) {
        btn.disabled = true;
        btn.title = "D\xE9sactiv\xE9 en mode jury (lecture seule)";
      } else {
        btn.addEventListener("click", function() {
          soumettreReponse(exercice);
        });
      }
      btnContainer.appendChild(btn);
      container.appendChild(btnContainer);
    }
  }
  function libelleSoumission(exercice) {
    const action = exercice.avec_jeu_de_test ? "Tester ma r\xE9ponse" : "Valider ma r\xE9ponse";
    const nombre = exercice.nb_soumissions_restantes;
    return `${action} (${nombre} tentative${nombre === 1 ? "" : "s"})`;
  }
  function soumettreReponse(exercice) {
    var _a, _b, _c, _d;
    const urlSoumission = document.getElementById("url-soumission").textContent;
    const exerciseId = exercice.id;
    let codeSubmission = "";
    let instanceResponse = "";
    if (exercice.code_a_soumettre === "python") {
      const consolePython = document.querySelector(`#console-python-${exerciseId} .testeur-python`);
      codeSubmission = ((_a = consolePython == null ? void 0 : consolePython.lireCodePython) == null ? void 0 : _a.call(consolePython)) || "";
      instanceResponse = ((_b = consolePython == null ? void 0 : consolePython.lireReponsePython) == null ? void 0 : _b.call(consolePython)) || "";
    } else {
      codeSubmission = ((_c = document.getElementById(`code-submission-${exerciseId}`)) == null ? void 0 : _c.value) || "";
      instanceResponse = ((_d = document.getElementById(`instance-response-${exerciseId}`)) == null ? void 0 : _d.value) || "";
    }
    const data = {
      exercice_id: exerciseId,
      code_soumis: codeSubmission,
      solution_instance: instanceResponse,
      revision_brouillon: exercice.revision_brouillon ?? 0
    };
    desactiveBoutonSoumission(exerciseId);
    fetch(urlSoumission, {
      method: "POST",
      credentials: "include",
      body: JSON.stringify(data),
      headers: {
        "X-CSRFToken": getCookie("csrftoken"),
        "Content-Type": "application/json"
      }
    }).then(async (response) => {
      var _a2;
      if (response.status === 413) {
        alert("\u26A0\uFE0F Votre code ou votre r\xE9ponse est trop long. Merci de raccourcir avant de soumettre.");
        return;
      }
      if (response.status === 429) {
        alert("Trop de soumissions. Veuillez patienter un peu et r\xE9essayez.");
        return;
      }
      const rawText = await response.text();
      try {
        const data2 = JSON.parse(rawText);
        if (!response.ok || data2.success !== true) {
          alert(data2.error || "La soumission n'a pas \xE9t\xE9 enregistr\xE9e.");
          return;
        }
        exercice.nb_soumissions_restantes = data2.nb_soumissions_restantes;
        if (typeof data2.revision_brouillon === "number" && data2.revision_brouillon >= (exercice.revision_brouillon ?? 0)) {
          exercice.revision_brouillon = data2.revision_brouillon;
          exercice.code_brouillon = data2.code_brouillon;
        }
        const btn = document.getElementById(`btn-submit-participant-${exerciseId}`);
        if (btn) {
          btn.textContent = libelleSoumission(exercice);
        }
        if (response.ok && data2.success === true && typeof data2.code_enregistre === "string") {
          (_a2 = brouillonPourExercice(exerciseId)) == null ? void 0 : _a2.apresSoumission(codeSubmission);
        }
        exercice.code_enregistre = data2.code_enregistre;
        exercice.reponse_jeu_de_test_enregistree = data2.reponse_jeu_de_test_enregistree;
        mettreAJourExercice(exercice);
        if (exercice.retour_en_direct) {
          const codeRempli = exercice.code_enregistre && exercice.code_enregistre.trim().length > 0;
          mettreAJourIndicateurs(exerciseId, data2.reponse_valide, codeRempli, data2.code_requis);
        }
      } catch (err) {
        console.error("Erreur JSON :", err);
        console.error("Contenu re\xE7u :", rawText);
      }
    }).catch((error) => {
      console.error("Erreur soumission :", error);
      activeBoutonSoumission(exerciseId);
    }).finally(() => mettreAJourBoutonSoumission(exercice));
  }
  function mettreAJourValeursExercice(exercice) {
    if (exercice.avec_jeu_de_test) {
      const inputReponse = document.getElementById(`instance-response-${exercice.id}`);
      if (inputReponse) {
        inputReponse.value = exercice.reponse_jeu_de_test_enregistree || "";
      }
    }
    if (exercice.code_a_soumettre === "autre") {
      const textarea = document.getElementById(`code-submission-${exercice.id}`);
      if (textarea) {
        textarea.value = exercice.code_enregistre || "";
      }
    }
    const info = document.getElementById(`soumissions-info-${exercice.id}`);
    if (info) {
      info.textContent = `Soumissions restantes : ${exercice.nb_soumissions_restantes}`;
    }
    const btn = document.getElementById(`btn-submit-participant-${exercice.id}`);
    if (btn) {
      btn.disabled = exercice.nb_soumissions_restantes <= 0;
    }
  }
  function mettreAJourBoutonSoumission(exercice) {
    if (exercice.nb_soumissions_restantes === 0) {
      desactiveBoutonSoumission(exercice.id);
    } else {
      activeBoutonSoumission(exercice.id);
    }
  }
  function mettreAJourExercice(exercice) {
    mettreAJourValeursExercice(exercice);
    mettreAJourBoutonSoumission(exercice);
  }

  // static/js/affichage_exercices/main.js
  window.olympiadesInterfaceChargee = true;
  document.addEventListener("DOMContentLoaded", () => {
    if (!document.getElementById("exercises-data")) return;
    const lectureSeule = document.body.dataset.lectureSeule === "true";
    const exercices = JSON.parse(document.getElementById("exercises-data").textContent);
    const container = document.getElementById("exercice-container");
    const unParUn = document.body.dataset.unParUn === "true";
    const btnGauche = document.getElementById("btn-nav-left");
    const btnDroite = document.getElementById("btn-nav-right");
    btnGauche.addEventListener("click", () => {
      prevExercise(exercices);
      creerElementsExercice(exercices[currentExerciseIndex], container, lectureSeule);
      mettreAJourValeursExercice(exercices[currentExerciseIndex]);
      updateButtonStates();
    });
    btnDroite.addEventListener("click", () => {
      nextExercise(exercices);
      creerElementsExercice(exercices[currentExerciseIndex], container, lectureSeule);
      mettreAJourValeursExercice(exercices[currentExerciseIndex]);
      updateButtonStates();
    });
    function updateButtonStates() {
      btnGauche.style.display = currentExerciseIndex === 0 || unParUn ? "none" : "inline-block";
      btnDroite.style.display = currentExerciseIndex >= exercices.length - 1 ? "none" : "inline-block";
    }
    if (exercices.length > 0) {
      initIndicateursEtats(exercices);
      creerElementsExercice(exercices[currentExerciseIndex], container, lectureSeule);
      mettreAJourValeursExercice(exercices[currentExerciseIndex]);
      indicateurExoCourants(exercices[currentExerciseIndex].id, exercices);
    }
    updateButtonStates();
    function alignerBoutonsNavigation() {
      const container2 = document.querySelector(".exercise-box");
      const btnLeft = document.getElementById("btn-nav-left");
      const btnRight = document.getElementById("btn-nav-right");
      if (!container2 || !btnLeft || !btnRight) return;
      const rect = container2.getBoundingClientRect();
      const offsetGauche = rect.left;
      const offsetDroite = window.innerWidth - rect.right;
      btnLeft.style.left = `${offsetGauche - 60}px`;
      btnRight.style.right = `${offsetDroite - 60}px`;
    }
    window.addEventListener("load", alignerBoutonsNavigation);
    window.addEventListener("resize", alignerBoutonsNavigation);
  });
  document.addEventListener("DOMContentLoaded", (event) => {
    if (!window.hljs) return;
    document.querySelectorAll("pre code").forEach((block) => {
      hljs.highlightElement(block);
    });
  });
})();
