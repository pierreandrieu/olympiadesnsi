import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {test} from "node:test";

const source = (await readFile(new URL("../../static/js/affichage_exercices/brouillon_serveur.js", import.meta.url), "utf8"))
    .replace('import {getCookie} from "./cookies.js";', 'const getCookie = () => "jeton";');
const {synchroniserBrouillon} = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
globalThis.document = {body: {dataset: {urlBrouillon: "/brouillon/"}}};

test("Aucune requête pour un code déjà sauvegardé", async () => {
    globalThis.fetch = () => { throw new Error("appel inattendu"); };
    assert.equal(await synchroniserBrouillon({id: 1, code_brouillon: "a"}, "a"), "ok");
});
test("Une sauvegarde transmet la révision et met à jour la référence", async () => {
    globalThis.fetch = async (url, options) => {
        assert.equal(url, "/brouillon/");
        assert.equal(options.headers["X-CSRFToken"], "jeton");
        assert.deepEqual(JSON.parse(options.body), {exercice_id: 1, code: "b", revision: 3});
        return {ok: true, json: async () => ({success: true, revision: 4})};
    };
    const exercice = {id: 1, code_brouillon: "a", revision_brouillon: 3};
    assert.equal(await synchroniserBrouillon(exercice, "b"), "ok");
    assert.equal(exercice.code_brouillon, "b");
    assert.equal(exercice.revision_brouillon, 4);
});
test("Un conflit ne remplace pas la version connue", async () => {
    globalThis.fetch = async () => ({ok: false, status: 409});
    const exercice = {id: 1, code_brouillon: "a", revision_brouillon: 3};
    assert.equal(await synchroniserBrouillon(exercice, "b"), "indisponible");
    assert.equal(exercice.code_brouillon, "a");
    assert.equal(exercice.revision_brouillon, 3);
});
