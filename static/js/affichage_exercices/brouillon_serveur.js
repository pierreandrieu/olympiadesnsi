import {getCookie} from "./cookies.js";

// Un changement de code au plus par exécution ; pas de requête si rien n'a changé.
export async function synchroniserBrouillon(exercice, code) {
    const reference = exercice.code_brouillon ?? exercice.code_enregistre ?? "";
    if (code === reference) return "ok";
    const url = document.body.dataset.urlBrouillon;
    if (!url) return "indisponible";
    let delai;
    try {
        const controleur = typeof AbortController === "function" ? new AbortController() : null;
        const reponse = await Promise.race([
            fetch(url, {
                method: "POST", credentials: "same-origin",
                headers: {"Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken")},
                body: JSON.stringify({exercice_id: exercice.id, code,
                    revision: exercice.revision_brouillon ?? 0}),
                ...(controleur ? {signal: controleur.signal} : {}),
            }).then(async resultat => resultat.ok ? await resultat.json() : null),
            new Promise(resolve => {
                delai = setTimeout(() => {
                    resolve(null);
                    if (controleur) controleur.abort();
                }, 2500);
            }),
        ]);
        if (!reponse || !reponse.success || !Number.isInteger(reponse.revision)) return "indisponible";
        if (reponse.revision >= (exercice.revision_brouillon ?? 0)) {
            exercice.revision_brouillon = reponse.revision;
            exercice.code_brouillon = code;
        }
        return "ok";
    } catch (_) {
        return "indisponible";
    } finally {
        clearTimeout(delai);
    }
}
