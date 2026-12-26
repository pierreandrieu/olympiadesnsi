// Un moteur par exécution : aucune boucle Python ne bloque l'interface.
importScripts("../skulpt/skulpt.es5.min.js", "../skulpt/skulpt-stdlib.js");

self.onmessage = async ({data}) => {
    try {
        Sk.configure({
            output: texte => self.postMessage({type: "sortie", texte: String(texte)}),
            read: chemin => {
                const fichier = Sk.builtinFiles?.files?.[chemin];
                if (fichier === undefined) throw new Error("Fichier indisponible : " + chemin);
                return fichier;
            },
            __future__: Sk.python3,
            execLimit: 25000,
        });
        await Sk.misceval.asyncToPromise(() => Sk.importMainWithBody("<stdin>", false, data.code, true));
        self.postMessage({type: "termine"});
    } catch (erreur) {
        const cadres = Array.isArray(erreur.traceback) ? erreur.traceback : [];
        const cadre = cadres.find(c => /stdin|<stdin>|__main__/.test(c.filename || "")) || cadres[0];
        const trace = [...cadres].reverse().map(c => `  ${c.filename || "Programme"}, ligne ${c.lineno}`).join("\n");
        self.postMessage({type: "erreur", ligne: cadre?.lineno,
            message: (trace ? "Trace d'exécution :\n" + trace + "\n" : "") + String(erreur)});
    }
};
