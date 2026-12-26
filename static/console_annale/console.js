const code = document.getElementById("code");
const sortie = document.getElementById("sortie");
const erreurs = document.getElementById("erreurs");
const etat = document.getElementById("etat");
const executer = document.getElementById("executer");
const interrompre = document.getElementById("interrompre");
// Le moteur Python ne change pas : CodeMirror remplace seulement la saisie.
let editeur = null;
if (window.CodeMirror && CodeMirror.modes.python) {
    editeur = CodeMirror.fromTextArea(code, {
        mode: {name: "python", version: 3},
        lineNumbers: true,
        indentUnit: 4,
        tabSize: 4,
        indentWithTabs: false,
        smartIndent: true,
        lineWrapping: true,
        extraKeys: {
            Enter: "newlineAndIndent",
            Tab: ed => {
                if (ed.somethingSelected()) ed.indentSelection("add");
                else ed.replaceSelection(" ".repeat(4 - ed.getCursor().ch % 4), "end", "+input");
            },
            "Shift-Tab": "indentLess",
            Esc: () => (executer.disabled ? interrompre : executer).focus(),
            "Ctrl-Enter": () => { if (!executer.disabled) executer.click(); },
        },
    });
    editeur.getInputField().setAttribute("aria-label", "Code Python");
    editeur.getInputField().setAttribute("aria-describedby", "aide-editeur");
} else {
    // Le champ natif reste utilisable si les fichiers locaux ne sont pas installés.
    code.addEventListener("keydown", evenement => {
        if (evenement.key === "Escape") (executer.disabled ? interrompre : executer).focus();
        if (evenement.key === "Tab" && !evenement.shiftKey) {
            evenement.preventDefault();
            code.setRangeText("    ", code.selectionStart, code.selectionEnd, "end");
        }
    });
}
let moteur = null;
let delai = null;
function terminer(message, recreer = false) {
    clearTimeout(delai);
    if (recreer && moteur) { moteur.terminate(); moteur = null; }
    etat.textContent = message;
    executer.disabled = false;
    interrompre.disabled = true;
}
executer.onclick = () => {
    sortie.textContent = "";
    erreurs.textContent = "";
    executer.disabled = true;
    interrompre.disabled = false;
    etat.textContent = "Chargement ou exécution…";
    try {
        if (!moteur) moteur = new Worker("worker.js");
        moteur.onmessage = ({data}) => {
            if (data.type === "sortie" || data.type === "erreur") {
                const bloc = data.type === "sortie" ? sortie : erreurs;
                if (bloc.textContent.length + data.texte.length > 65536) {
                    terminer("Sortie excessive ; moteur arrêté.", true);
                    return;
                }
                bloc.textContent += data.texte;
            } else if (data.type === "termine") terminer("Exécution terminée.");
        };
        moteur.onerror = () => terminer("Moteur indisponible. Vérifiez les fichiers de Pyodide.", true);
        delai = setTimeout(() => terminer("Temps maximal dépassé.", true), 60000);
        moteur.postMessage(editeur ? editeur.getValue() : code.value);
    } catch (e) {
        terminer("Impossible de lancer le moteur.", true);
    }
};
interrompre.onclick = () => terminer("Exécution interrompue.", true);
