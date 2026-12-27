// Un brouillon limité à l'onglet, à l'équipe, à l'épreuve et à l'exercice.
// Il ne constitue pas une soumission et n'est jamais envoyé au jury.
export function ouvrirBrouillonPython(cle, stockage) {
    return {
        lire() {
            try {
                const brouillon = JSON.parse(stockage.getItem(cle));
                if (brouillon && typeof brouillon.code === "string" &&
                    typeof brouillon.reference === "string") return brouillon;
            } catch (_) {
                // Le stockage peut être bloqué ou indisponible.
            }
            return null;
        },
        conserver(code, reference) {
            try {
                if (code === reference) stockage.removeItem(cle);
                else stockage.setItem(cle, JSON.stringify({code, reference}));
                return true;
            } catch (_) {
                return false;
            }
        },
        apresSoumission(code) {
            // Ne pas effacer un brouillon plus récent que la soumission.
            try {
                if (this.lire()?.code === code) stockage.removeItem(cle);
            } catch (_) {
                // La soumission serveur reste indépendante du stockage local.
            }
        }
    };
}

export function brouillonPourExercice(exerciceId) {
    const {lectureSeule, brouillonEquipe, brouillonEpreuve} = document.body.dataset;
    if (lectureSeule === "true" || !brouillonEquipe || !brouillonEpreuve) return null;
    const cle = `olympiades:brouillon-python:v1:${brouillonEquipe}:${brouillonEpreuve}:${exerciceId}`;
    // L'accès à sessionStorage peut lui-même lever une exception.
    try {
        return ouvrirBrouillonPython(cle, window.sessionStorage);
    } catch (_) {
        return ouvrirBrouillonPython(cle, null);
    }
}
