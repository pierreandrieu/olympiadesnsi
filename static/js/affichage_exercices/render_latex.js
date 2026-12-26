// Les rendus MathJax sont séquentiels, même en naviguant rapidement.
let fileRendus = Promise.resolve();

/**
 * Insère immédiatement le HTML de l'énoncé (déjà nettoyé côté serveur).
 * Les expressions mathématiques sont rendues ensuite, sans bloquer l'exercice.
 */
export function renderLatex(latex, container) {
    const latexContainer = document.createElement('div');
    latexContainer.className = 'latex-content enonce-nsi';
    latexContainer.innerHTML = latex;
    container.appendChild(latexContainer);

    fileRendus = fileRendus.then(async () => {
        // La microtâche s'exécute après l'insertion du conteneur dans la page.
        // MathJax peut encore charger son extension de sécurité ui/safe.
        let pret = true;
        if (window.mathJaxPret) {
            pret = await window.mathJaxPret;
            // Si le délai a expiré, un moteur devenu disponible depuis peut néanmoins être utilisé.
            if (!pret && typeof window.MathJax?.typesetPromise === 'function') {
                const resultat = await Promise.race([
                    Promise.resolve(window.MathJax.startup?.promise).then(() => true),
                    new Promise(resolve => setTimeout(() => resolve(false), 500)),
                ]);
                pret = resultat;
            }
        } else if (window.MathJax?.startup?.promise) {
            await window.MathJax.startup.promise;
        }

        if (!latexContainer.isConnected) return;
        const moteur = window.MathJax;
        if (!pret || typeof moteur?.typesetPromise !== 'function') {
            console.warn('MathJax indisponible : les expressions LaTeX restent lisibles en texte.');
            return;
        }
        await moteur.typesetPromise([latexContainer]);
    }).catch(erreur => {
        console.warn('Rendu LaTeX indisponible ; l’énoncé reste affiché.', erreur);
    });
    return fileRendus;
}
