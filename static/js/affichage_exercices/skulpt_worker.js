// Un moteur par exécution : aucune boucle Python ne bloque l'interface.
importScripts("../skulpt/skulpt.es5.min.js", "../skulpt/skulpt-stdlib.js");

self.onmessage = async ({data}) => {
    let tampon = "";
    let tailleSortie = 0;
    const transmettre = () => {
        if (tampon) self.postMessage({type: "sortie", texte: tampon});
        tampon = "";
    };
    try {
        Sk.configure({
            output: valeur => {
                const texte = String(valeur);
                tailleSortie += texte.length;
                if (tailleSortie > 65536) throw new Error("Sortie trop volumineuse ; exécution interrompue.");
                tampon += texte;
                // Évite des milliers de messages individuels vers l'interface.
                if (tampon.length >= 1024) transmettre();
            },
            read: chemin => {
                const fichier = Sk.builtinFiles?.files?.[chemin];
                if (fichier === undefined) throw new Error("Fichier indisponible : " + chemin);
                return fichier;
            },
            __future__: Sk.python3,
            execLimit: 25000,
        });
        if (data.diagnostic) self.postMessage({type: "demarre"});
        await Sk.misceval.asyncToPromise(() => Sk.importMainWithBody("<stdin>", false, data.code, true));
        transmettre();
        self.postMessage({type: "termine"});
    } catch (erreur) {
        transmettre();
        const cadres = Array.isArray(erreur.traceback) ? erreur.traceback : [];
        const cadre = cadres.find(c => /stdin|<stdin>|__main__/.test(c.filename || "")) || cadres[0];
        const trace = [...cadres].reverse().map(c => `  ${c.filename || "Programme"}, ligne ${c.lineno}`).join("\n");
        self.postMessage({type: "erreur", ligne: cadre?.lineno,
            message: (trace ? "Trace d'exécution :\n" + trace + "\n" : "") + String(erreur)});
    }
};
