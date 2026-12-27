// Exécute de vrais navigateurs contre un runserver ou une préproduction.
const {chromium, firefox} = require("playwright");
const assert = require("node:assert/strict");
const adresse = process.env.BASE_URL || "http://127.0.0.1:8000";
const noms = (process.env.NAVIGATEURS || "chromium,firefox").split(",");
(async () => {
    for (const nom of noms) {
        const navigateur = await (nom === "firefox" ? firefox : chromium).launch(nom === "edge" ? {channel: "msedge"} : {});
        try {
            const page = await navigateur.newPage();
            const externes = [];
            page.on("request", requete => {
                if (/^https?:/.test(requete.url()) && new URL(requete.url()).origin !== new URL(adresse).origin) externes.push(requete.url());
            });
            await page.goto(adresse + "/diagnostic/");
            await page.waitForFunction(() => ["interface", "python", "boucle", "cookies"].every(id => {
                const cellule = document.getElementById(id);
                return cellule && (cellule.className === "ok" || cellule.className === "echec");
            }), undefined, {timeout: 30000});
            for (const id of ["interface", "python", "boucle", "cookies", "editeur"]) {
                assert.equal(await page.locator("#" + id).getAttribute("class"), "ok", nom + " : " + id);
            }
            assert.deepEqual(externes, [], "Ressources externes : " + externes.join(", "));
            console.log(nom + " : diagnostic réussi");
        } finally { await navigateur.close(); }
    }
})().catch(erreur => { console.error(erreur); process.exitCode = 1; });
