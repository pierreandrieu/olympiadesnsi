import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {runInNewContext} from "node:vm";
import {test} from "node:test";

const source = await readFile(new URL("../../static/js/diagnostic_client.js", import.meta.url), "utf8");

function simuler({python = true, editeur = true} = {}) {
    const ids = ["interface", "editeur", "python", "boucle", "math", "stockage", "cookies", "copie"];
    const cellules = Object.fromEntries([...ids, ...ids.map(id => "info-" + id), "bilan", "conclusion", "tester-copie", "coller"]
        .map(id => [id, {className: "", textContent: ""}]));
    const document = {getElementById: id => cellules[id], cookie: "", body: {getAttribute: () => "/worker"}, querySelector: () => ({})};
    let travailleur;
    let minuteur;
    class Worker {
        constructor() { if (!python) throw new Error("Python indisponible"); travailleur = this; }
        postMessage() {}
        terminate() { this.arrete = true; }
    }
    runInNewContext(source, {
        document,
        window: {olympiadesInterfaceChargee: true, mathJaxPret: {then: fonction => fonction(true)}},
        CodeMirror: {fromTextArea() {
            if (!editeur) throw new Error("Éditeur indisponible");
            return {getValue: () => "print(6)", toTextArea() {}};
        }},
        sessionStorage: {setItem() {}, getItem: () => "test", removeItem() {}},
        Worker,
        navigator: {clipboard: {writeText: () => ({then: fonction => fonction()})}},
        setTimeout: fonction => { minuteur = fonction; return 1; }, clearTimeout() {},
    });
    if (travailleur) {
        travailleur.onmessage({data: {type: "sortie", texte: "6"}});
        travailleur.onmessage({data: {type: "termine"}});
        travailleur.onmessage({data: {type: "demarre"}});
        minuteur();
    }
    return cellules;
}

test("Le succès de l'arrêt de boucle est présenté comme un résultat positif", () => {
    const cellules = simuler();
    assert.equal(cellules.boucle.className, "ok");
    assert.equal(cellules.boucle.textContent, "Réussi");
    assert.match(cellules["info-boucle"].textContent, /sans bloquer la page/);
    assert.equal(cellules.bilan.className, "ok");
});

test("Une panne de Python donne une consigne compréhensible", () => {
    const cellules = simuler({python: false});
    assert.equal(cellules.bilan.className, "echec");
    assert.match(cellules["info-python"].textContent, /mode simplifié/);
    assert.equal(cellules.boucle.textContent, "Non vérifié");
});

test("La copie doit être vérifiée par collage", () => {
    const cellules = simuler();
    cellules["tester-copie"].onclick();
    assert.equal(cellules.copie.textContent, "À terminer");
    cellules.coller.value = "Olympiades NSI";
    cellules.coller.oninput();
    assert.equal(cellules.copie.className, "ok");
});

test("Une panne de l'éditeur donne une limitation, pas un blocage", () => {
    const cellules = simuler({editeur: false});
    assert.equal(cellules.bilan.className, "attention");
    assert.match(cellules["info-editeur"].textContent, /sans aide/);
});
