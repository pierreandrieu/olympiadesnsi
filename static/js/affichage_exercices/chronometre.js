// Le serveur fournit le temps restant à chaque ouverture ; aucun stockage local.
(function () {
    var donnees = document.getElementById("temps-restant-data");
    var affichage = document.getElementById("temps-restant");
    if (!donnees || !affichage) return;
    var secondes = JSON.parse(donnees.textContent);
    if (typeof secondes !== "number") return;
    var horloge = window.performance && typeof performance.now === "function"
        ? function () { return performance.now(); } : Date.now;
    var fin = horloge() + secondes * 1000;
    function deux(n) { return ("0" + n).slice(-2); }
    function actualiser() {
        var reste = Math.max(0, Math.ceil((fin - horloge()) / 1000));
        affichage.textContent = deux(Math.floor(reste / 3600)) + ":" +
            deux(Math.floor(reste % 3600 / 60)) + ":" + deux(reste % 60);
        if (!reste) clearInterval(intervalle);
    }
    var intervalle = setInterval(actualiser, 500);
    actualiser();
})();
