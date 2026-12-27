(function () {
    var formulaires = document.querySelectorAll("form[data-exercice]");
    for (var i = 0; i < formulaires.length; i++) installer(formulaires[i]);
    function installer(formulaire) {
        var executer = formulaire.querySelector("[data-executer]");
        if (!executer) return;
        var arreter = formulaire.querySelector("[data-arreter]");
        var code = formulaire.elements.code_soumis;
        var reponse = formulaire.elements.solution_instance;
        var revision = formulaire.elements.revision_brouillon;
        var sortie = formulaire.querySelector("[data-sortie]");
        var statut = formulaire.querySelector("[data-statut]");
        var worker = null, minuteur, generation = 0;
        var cle = "olympiades:brouillon-python:v1:" + document.body.getAttribute("data-equipe") + ":" + document.body.getAttribute("data-epreuve") + ":" + formulaire.getAttribute("data-exercice");
        try {
            var local = JSON.parse(sessionStorage.getItem(cle));
            if (local && local.reference === code.value && local.code !== code.value) {
                code.value = local.code;
                if (reponse) reponse.value = "";
                statut.textContent = "Brouillon local restauré.";
            } else if (local && local.code !== code.value) {
                var restaurer = document.createElement("button");
                restaurer.type = "button";
                restaurer.textContent = "Restaurer le brouillon local";
                restaurer.onclick = function () {
                    code.value = local.code;
                    if (reponse) reponse.value = "";
                    formulaire.removeChild(restaurer);
                };
                formulaire.appendChild(restaurer);
            }
        } catch (_) {}
        if (!window.Worker) {
            statut.textContent = "Python ne fonctionne pas sur cette page. Utilisez le logiciel Python autorisé par votre professeur et recopiez le résultat demandé.";
            return;
        }
        var saisieManuelle = formulaire.querySelector("[data-saisie-manuelle]");
        var libelleSortie = formulaire.querySelector("[data-label-sortie]");
        var aideSortie = formulaire.querySelector("[data-aide-sortie]");
        if (reponse) {
            reponse.readOnly = true;
            libelleSortie.textContent = "Sortie Python";
            aideSortie.hidden = false;
            saisieManuelle.hidden = false;
            saisieManuelle.onclick = function () {
                terminer();
                reponse.readOnly = !reponse.readOnly;
                reponse.value = "";
                sortie.textContent = "";
                libelleSortie.textContent = reponse.readOnly ? "Sortie Python" : "Sortie Python (à reporter)";
                aideSortie.textContent = reponse.readOnly
                    ? "Exécutez le programme : sa sortie est reportée automatiquement. Testez votre réponse lorsqu'elle contient uniquement le résultat demandé."
                    : "Exécutez votre programme dans le logiciel Python autorisé par votre professeur, puis collez uniquement le résultat demandé.";
                saisieManuelle.textContent = reponse.readOnly ? "J’utilise Python sur mon ordinateur" : "Exécuter Python sur cette page";
                if (!reponse.readOnly) reponse.focus();
            };
        }
        executer.hidden = false;
        arreter.hidden = false;
        arreter.disabled = true;
        function terminer() {
            generation++;
            if (worker) worker.terminate();
            worker = null;
            clearTimeout(minuteur);
            executer.disabled = false;
            arreter.disabled = true;
        }
        arreter.onclick = function () { terminer(); statut.textContent = "Exécution interrompue."; };
        code.oninput = function () {
            terminer();
            if (reponse) reponse.value = "";
            sortie.textContent = "";
        };
        var reference = code.defaultValue;
        executer.onclick = function () {
            if (reponse && !reponse.readOnly) saisieManuelle.click();
            terminer();
            var texte = code.value, numero = generation, localOK = false;
            sortie.textContent = "";
            sortie.hidden = false;
            statut.textContent = "";
            if (reponse) reponse.value = "";
            try {
                sessionStorage.setItem(cle, JSON.stringify({code: texte, reference: reference}));
                localOK = true;
            } catch (_) {}
            executer.disabled = true;
            arreter.disabled = false;
            function lancer() {
                if (numero !== generation) return;
                try {
                    worker = new Worker(document.body.getAttribute("data-worker-python"));
                    worker.onmessage = function (e) {
                        var message = e.data;
                        if (message.type === "sortie") sortie.textContent += message.texte;
                        if (message.type === "termine") {
                            if (reponse) {
                                reponse.value = sortie.textContent.trim();
                                sortie.hidden = true;
                            }
                            terminer();
                        }
                        if (message.type === "erreur") { statut.textContent = message.message; terminer(); }
                    };
                    worker.onerror = function () { statut.textContent = "Python ne fonctionne pas sur cette page. Utilisez le logiciel Python autorisé par votre professeur."; terminer(); };
                    minuteur = setTimeout(function () { statut.textContent = "Temps maximal dépassé."; terminer(); }, 30000);
                    worker.postMessage({code: texte});
                } catch (_) { statut.textContent = "Python ne fonctionne pas sur cette page. Utilisez le logiciel Python autorisé par votre professeur."; terminer(); }
            }
            if (texte === reference) { lancer(); return; }
            var xhr = new XMLHttpRequest();
            xhr.open("POST", document.body.getAttribute("data-url-brouillon"));
            xhr.timeout = 2500;
            xhr.setRequestHeader("Content-Type", "application/json");
            xhr.setRequestHeader("X-CSRFToken", formulaire.elements.csrfmiddlewaretoken.value);
            function echec() { if (numero !== generation) return; statut.textContent = localOK ? "Brouillon local uniquement." : "Brouillon non sauvegardé."; lancer(); }
            xhr.onload = function () {
                if (numero !== generation) return;
                try {
                    var resultat = JSON.parse(xhr.responseText);
                    if (xhr.status !== 200 || !resultat.success) return echec();
                    revision.value = resultat.revision;
                    reference = texte;
                    try {
                        var actuel = JSON.parse(sessionStorage.getItem(cle));
                        if (actuel && actuel.code === texte) sessionStorage.removeItem(cle);
                    } catch (_) {}
                    statut.textContent = "";
                    lancer();
                } catch (_) { echec(); }
            };
            xhr.onerror = xhr.ontimeout = echec;
            try { xhr.send(JSON.stringify({exercice_id: Number(formulaire.getAttribute("data-exercice")), code: texte, revision: Number(revision.value)})); }
            catch (_) { echec(); }
        };
    }
})();
