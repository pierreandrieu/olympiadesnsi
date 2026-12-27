(() => {
  // static/js/affichage_exercices/skulpt_worker.js
  importScripts("../skulpt/skulpt.es5.min.js", "../skulpt/skulpt-stdlib.js");
  self.onmessage = async ({ data }) => {
    let tampon = "";
    let tailleSortie = 0;
    const transmettre = () => {
      if (tampon) self.postMessage({ type: "sortie", texte: tampon });
      tampon = "";
    };
    try {
      Sk.configure({
        output: (valeur) => {
          const texte = String(valeur);
          tailleSortie += texte.length;
          if (tailleSortie > 65536) throw new Error("Sortie trop volumineuse ; ex\xE9cution interrompue.");
          tampon += texte;
          if (tampon.length >= 1024) transmettre();
        },
        read: (chemin) => {
          var _a, _b;
          const fichier = (_b = (_a = Sk.builtinFiles) == null ? void 0 : _a.files) == null ? void 0 : _b[chemin];
          if (fichier === void 0) throw new Error("Fichier indisponible : " + chemin);
          return fichier;
        },
        __future__: Sk.python3,
        execLimit: 25e3
      });
      if (data.diagnostic) self.postMessage({ type: "demarre" });
      await Sk.misceval.asyncToPromise(() => Sk.importMainWithBody("<stdin>", false, data.code, true));
      transmettre();
      self.postMessage({ type: "termine" });
    } catch (erreur) {
      transmettre();
      const cadres = Array.isArray(erreur.traceback) ? erreur.traceback : [];
      const cadre = cadres.find((c) => /stdin|<stdin>|__main__/.test(c.filename || "")) || cadres[0];
      const trace = [...cadres].reverse().map((c) => `  ${c.filename || "Programme"}, ligne ${c.lineno}`).join("\n");
      self.postMessage({
        type: "erreur",
        ligne: cadre == null ? void 0 : cadre.lineno,
        message: (trace ? "Trace d'ex\xE9cution :\n" + trace + "\n" : "") + String(erreur)
      });
    }
  };
})();
