import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {runInNewContext} from "node:vm";
import {test} from "node:test";

const source = await readFile(new URL("../../static/js/affichage_exercices/simple.js", import.meta.url), "utf8");

function simuler(workerDisponible = true) {
    const champs = {};
    for (const nom of ["executer", "arreter", "sortie", "statut", "saisie-manuelle", "label-sortie", "aide-sortie"]) {
        champs[nom] = {hidden: true, textContent: "", focus() {}, click() { this.onclick(); }};
    }
    const reponse = {value: "", readOnly: false, focus() {}};
    const code = {value: "print(2)", defaultValue: "print(2)"};
    const revision = {value: "1"};
    const formulaire = {
        elements: {code_soumis: code, solution_instance: reponse, revision_brouillon: revision, csrfmiddlewaretoken: {value: "jeton"}},
        querySelector: selecteur => champs[selecteur.slice(6, -1)],
        getAttribute: () => "1"
    };
    let travailleur, sauvegardes = 0;
    class Worker {
        constructor() { travailleur = this; }
        terminate() {}
        postMessage({code}) { this.code = code; }
    }
    class XMLHttpRequest {
        open() {}
        setRequestHeader() {}
        send(contenu) {
            sauvegardes++;
            assert.equal(JSON.parse(contenu).code, code.value);
            this.status = 200;
            this.responseText = '{"success":true,"revision":2}';
            this.onload();
        }
    }
    runInNewContext(source, {
        document: {querySelectorAll: () => [formulaire], body: {getAttribute: () => "/test"}},
        window: {Worker: workerDisponible ? Worker : undefined}, Worker, XMLHttpRequest,
        sessionStorage: {getItem: () => null, setItem() {}, removeItem() {}},
        setTimeout: () => 1, clearTimeout() {}
    });
    return {champs, code, reponse, revision, travailleur: () => travailleur, sauvegardes: () => sauvegardes};
}

test("La sortie intégrée est en lecture seule et le code est sauvegardé avant l'exécution", () => {
    const {champs, code, reponse, revision, travailleur, sauvegardes} = simuler();
    assert.equal(reponse.readOnly, true);
    code.value = "print(3)";
    champs.executer.click();
    assert.equal(sauvegardes(), 1);
    assert.equal(revision.value, 2);
    assert.equal(champs.statut.textContent, "");
    assert.equal(travailleur().code, "print(3)");
    travailleur().onmessage({data: {type: "sortie", texte: "3\n"}});
    travailleur().onmessage({data: {type: "termine"}});
    assert.equal(reponse.value, "3");
    assert.equal(champs.sortie.hidden, true);
    code.oninput();
    assert.equal(reponse.value, "");
});

test("La saisie manuelle est réversible et ne bloque pas une nouvelle exécution", () => {
    const {champs, reponse, travailleur} = simuler();
    champs["saisie-manuelle"].click();
    assert.equal(reponse.readOnly, false);
    champs.executer.click();
    assert.equal(reponse.readOnly, true);
    assert.equal(travailleur().code, "print(2)");
});

test("Sans Worker, le résultat reste saisissable", () => {
    const {champs, reponse} = simuler(false);
    assert.equal(reponse.readOnly, false);
    assert.match(champs.statut.textContent, /logiciel Python autorisé/);
});
