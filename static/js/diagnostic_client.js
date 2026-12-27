// Ce script volontairement classique (ES5) doit fonctionner même sur un poste ancien.
(function () {
    var ids = ["interface", "editeur", "python", "boucle", "math", "stockage", "cookies", "copie"];
    var critiques = ["interface", "python", "boucle", "cookies"];
    // Chaque résultat explique concrètement son effet sur le concours.
    var messages = {
        interface: ["L'affichage habituel peut être utilisé.", "Essayez le mode simplifié, accessible en haut de chaque exercice."],
        editeur: ["La coloration et l'aide à la saisie sont disponibles.", "Le code peut être saisi sans aide à la mise en forme."],
        python: ["Les élèves peuvent exécuter leur code sur le site.", "Essayez le mode simplifié. Si Python ne fonctionne toujours pas, utilisez le logiciel Python autorisé au lycée."],
        boucle: ["Une boucle a été arrêtée sans bloquer la page.", "Vérifiez l'arrêt d'un programme en mode simplifié avant le concours."],
        math: ["Les formules s'affichent correctement.", "Certaines formules risquent d'être difficiles à lire."],
        stockage: ["Une copie de secours peut rester dans l'onglet.", "La copie de secours locale manque ; testez la sauvegarde sur le site."],
        cookies: ["Le navigateur accepte le cookie de test.", "La connexion risque d'échouer. Vérifiez avec un compte d'annales."],
        copie: ["Le texte a bien été collé.", "Sélectionnez le texte et utilisez Ctrl+C puis Ctrl+V."]
    };
    function actualiser() {
        var attente = false, echec = false, avertissement = false;
        for (var i = 0; i < ids.length; i++) {
            var id = ids[i], ligne = document.getElementById(id);
            if (ligne.className === "echec") echec = true;
            if (ligne.className === "attention") avertissement = true;
            if (id !== "copie" && ligne.className !== "ok" && ligne.className !== "echec" && ligne.className !== "attention") attente = true;
        }
        var bilan = document.getElementById("bilan");
        bilan.className = echec ? "echec" : attente || avertissement ? "attention" : "ok";
        bilan.textContent = echec ? "Certaines fonctions importantes sont à vérifier."
            : attente ? "Vérifications en cours…" : avertissement ? "Poste utilisable sous réserve des limites ci-dessous."
                : "Les vérifications essentielles sont réussies.";
        document.getElementById("conclusion").textContent = echec
            ? "Suivez les conseils du tableau, puis testez la connexion, Python et une soumission dans une annale."
            : attente ? "Attendez la fin des vérifications."
                : "Pour terminer, testez la connexion, Python et une soumission dans une annale.";
    }
    function resultat(id, ok, description) {
        var cellule = document.getElementById(id);
        cellule.className = ok ? "ok" : (critiques.indexOf(id) !== -1 ? "echec" : "attention");
        cellule.textContent = description || (ok ? "Réussi" : "Indisponible");
        document.getElementById("info-" + id).textContent = messages[id][ok ? 0 : 1];
        actualiser();
    }
    resultat("interface", window.olympiadesInterfaceChargee === true);
    try {
        var editeur = CodeMirror.fromTextArea(document.querySelector("#probe-editeur textarea"), {mode: "python"});
        resultat("editeur", editeur.getValue() === "print(6)");
        editeur.toTextArea();
    } catch (_) { resultat("editeur", false); }
    try {
        var cle = "olympiades:diagnostic";
        sessionStorage.setItem(cle, "test");
        resultat("stockage", sessionStorage.getItem(cle) === "test");
        sessionStorage.removeItem(cle);
    } catch (_) { resultat("stockage", false); }
    try {
        document.cookie = "olympiades_diagnostic=1; SameSite=Lax; path=/";
        resultat("cookies", document.cookie.indexOf("olympiades_diagnostic=1") >= 0);
        document.cookie = "olympiades_diagnostic=; Max-Age=0; path=/";
    } catch (_) { resultat("cookies", false); }
    document.getElementById("tester-copie").onclick = function () {
        try {
            navigator.clipboard.writeText("Olympiades NSI").then(
                function () {
                    var cellule = document.getElementById("copie");
                    cellule.className = "";
                    cellule.textContent = "À terminer";
                    document.getElementById("info-copie").textContent = "Collez le texte dans le champ ci-dessous.";
                    actualiser();
                },
                function () { resultat("copie", false, "Copie automatique indisponible"); }
            );
        } catch (_) { resultat("copie", false, "Copie automatique indisponible"); }
    };
    document.getElementById("coller").oninput = function () {
        resultat("copie", this.value.trim() === "Olympiades NSI",
            this.value.trim() === "Olympiades NSI" ? "Collage vérifié" : "Texte différent du résultat attendu");
    };
    var mathDelai = setTimeout(function () { resultat("math", false, "Délai dépassé"); }, 16000);
    if (window.mathJaxPret) {
        window.mathJaxPret.then(function (pret) {
            clearTimeout(mathDelai);
            resultat("math", !!pret && !!document.querySelector("#probe-math mjx-container"));
        }, function () { clearTimeout(mathDelai); resultat("math", false); });
    } else { clearTimeout(mathDelai); resultat("math", false); }

    var worker, minuteur, sortie = "", phase = 1;
    function echecPython() {
        if (worker) worker.terminate();
        clearTimeout(minuteur);
        if (phase === 1) resultat("python", false);
        resultat("boucle", false, "Non vérifié");
    }
    try {
        worker = new Worker(document.body.getAttribute("data-worker-python"));
        minuteur = setTimeout(echecPython, 12000);
        worker.onerror = echecPython;
        worker.onmessage = function (e) {
            var message = e.data;
            if (phase === 1) {
                if (message.type === "sortie") sortie += message.texte;
                if (message.type === "erreur") return echecPython();
                if (message.type === "termine") {
                    if (sortie.trim() !== "6") return echecPython();
                    resultat("python", true);
                    phase = 2;
                    clearTimeout(minuteur);
                    minuteur = setTimeout(echecPython, 8000);
                    worker.postMessage({code: "while True:\n    pass", diagnostic: true});
                }
            } else if (message.type === "demarre") {
                clearTimeout(minuteur);
                minuteur = setTimeout(function () {
                    worker.terminate();
                    resultat("boucle", true, "Réussi");
                }, 300);
            }
        };
        worker.postMessage({code: "print(sum([1, 2, 3]))"});
    } catch (_) { echecPython(); }
})();
