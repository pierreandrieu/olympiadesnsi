document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-copier-jeu]").forEach(bouton => {
        bouton.addEventListener("click", async () => {
            const section = bouton.closest(".annale-jeu");
            const jeu = section.querySelector("[data-jeu-public]");
            const etat = section.querySelector("[data-copie-etat]");
            try {
                await navigator.clipboard.writeText(jeu.textContent);
                etat.textContent = "Jeu de test copié.";
            } catch (erreur) {
                // Si le presse-papiers est indisponible, sélectionner le texte.
                const selection = window.getSelection();
                const plage = document.createRange();
                plage.selectNodeContents(jeu);
                selection.removeAllRanges();
                selection.addRange(plage);
                etat.textContent = "Texte sélectionné ; utilisez Ctrl+C pour le copier.";
            }
        });
    });
});
