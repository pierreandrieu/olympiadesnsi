// Pyodide n'est chargé qu'à la première utilisation.
importScripts("pyodide/pyodide.js");
let moteur;
self.onmessage = async ({data: code}) => {
    try {
        moteur ??= await loadPyodide({indexURL: new URL("pyodide/", self.location.href).href});
        moteur.setStdout({batched: texte => self.postMessage({type: "sortie", texte: texte + "\n"})});
        moteur.setStderr({batched: texte => self.postMessage({type: "erreur", texte: texte + "\n"})});
        const contexte = moteur.toPy({});
        try {
            await moteur.runPythonAsync(code, {globals: contexte});
        } finally {
            contexte.destroy();
        }
    } catch (erreur) {
        self.postMessage({type: "erreur", texte: String(erreur)});
    } finally {
        self.postMessage({type: "termine"});
    }
};
