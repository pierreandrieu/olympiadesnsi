import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {runInNewContext} from "node:vm";
import {test} from "node:test";

const source = await readFile(new URL("../../static/js/affichage_exercices/brouillon_python.js", import.meta.url), "utf8");
const {ouvrirBrouillonPython} = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));

const stockage = () => {
    const donnees = new Map();
    return {
        getItem: cle => donnees.get(cle) ?? null,
        setItem: (cle, valeur) => donnees.set(cle, valeur),
        removeItem: cle => donnees.delete(cle),
    };
};

test("Restauration après rechargement et séparation des clefs", () => {
    const memoire = stockage();
    assert.equal(ouvrirBrouillonPython("equipe-1:exo-1", memoire).conserver("while True: pass", ""), true);
    assert.deepEqual(ouvrirBrouillonPython("equipe-1:exo-1", memoire).lire(),
        {code: "while True: pass", reference: ""});
    assert.equal(ouvrirBrouillonPython("equipe-2:exo-1", memoire).lire(), null);
    assert.equal(ouvrirBrouillonPython("equipe-1:exo-2", memoire).lire(), null);
});
test("Une soumission ne supprime pas un brouillon plus récent", () => {
    const brouillon = ouvrirBrouillonPython("exo", stockage());
    brouillon.conserver("nouveau", "ancien");
    brouillon.apresSoumission("ancien");
    assert.equal(brouillon.lire().code, "nouveau");
    brouillon.apresSoumission("nouveau");
    assert.equal(brouillon.lire(), null);
    brouillon.conserver("", "ancien");
    assert.equal(brouillon.lire().code, "");
    brouillon.conserver("ancien", "ancien");
    assert.equal(brouillon.lire(), null);
});
test("Le stockage indisponible ne bloque pas la console", () => {
    const brouillon = ouvrirBrouillonPython("exo", null);
    assert.equal(brouillon.lire(), null);
    assert.equal(brouillon.conserver("code", ""), false);
});
const worker = await readFile(new URL("../../static/js/affichage_exercices/skulpt_worker.js", import.meta.url), "utf8");

async function simulerWorker(imprimer) {
    const messages = [];
    let configuration;
    const self = {postMessage: message => messages.push(message)};
    const Sk = {
        configure: options => { configuration = options; },
        python3: {},
        misceval: {asyncToPromise: async fonction => fonction()},
        importMainWithBody: () => imprimer(configuration.output),
    };
    runInNewContext(worker, {self, Sk, importScripts() {}});
    await self.onmessage({data: {code: "code"}});
    return messages;
}

test("Les sorties normales sont préservées", async () => {
    const messages = await simulerWorker(sortie => { sortie("Bonjour"); sortie("\n"); });
    assert.equal(messages[0].texte, "Bonjour\n");
    assert.equal(messages.at(-1).type, "termine");
});
test("Une boucle qui imprime ne peut pas inonder l'interface", async () => {
    const messages = await simulerWorker(sortie => { for (let i = 0; i < 100000; i++) sortie("x"); });
    assert.equal(messages.at(-1).type, "erreur");
    assert.match(messages.at(-1).message, /Sortie trop volumineuse/);
    const sorties = messages.filter(message => message.type === "sortie");
    assert.ok(sorties.length <= 64);
    assert.equal(sorties.reduce((total, message) => total + message.texte.length, 0), 65536);
});
