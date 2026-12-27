import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {runInNewContext} from 'node:vm';
import {test} from 'node:test';

const source = await readFile(new URL('../../static/js/creation_exercice.js', import.meta.url), 'utf8');

function creerFormulaire(avecJeu, avecRetour) {
    const creerElement = (checked = false) => ({
        checked, disabled: false, value: '', ecouteurs: {},
        classList: {remove() {}, toggle() {}},
        addEventListener(type, fonction) { this.ecouteurs[type] = fonction; },
    });
    const jeu = creerElement(avecJeu);
    const retour = creerElement(avecRetour);
    const elements = {
        id_avec_jeu_de_test: jeu, id_retour_en_direct: retour,
        separateur_jeux_de_test: creerElement(), separateur_resultats: creerElement(),
        id_jeux_de_test: creerElement(), id_resultats_jeux_de_test: creerElement(),
        nombre_jeux_test: creerElement(), nombre_resultats: creerElement(),
    };
    const document = {
        addEventListener(type, fonction) { fonction(); },
        getElementById(id) { return elements[id]; },
        querySelectorAll(selecteur) { return selecteur === '.hiddenjdt' ? [retour] : []; },
        querySelector() { return creerElement(); },
    };
    runInNewContext(source, {document});
    return {jeu, retour, basculer(valeur) {
        jeu.checked = valeur;
        jeu.ecouteurs.change();
    }};
}

test('Cocher le jeu active le retour par défaut', () => {
    const f = creerFormulaire(false, false);
    assert.equal(f.retour.disabled, true);
    f.basculer(true);
    assert.equal(f.retour.checked, true);
    assert.equal(f.retour.disabled, false);
    f.basculer(false);
    assert.equal(f.retour.checked, false);
    assert.equal(f.retour.disabled, true);
});

test('À l’édition, le choix explicite de désactiver le retour est conservé', () => {
    const f = creerFormulaire(true, false);
    assert.equal(f.retour.checked, false);
    assert.equal(f.retour.disabled, false);
});

test('À l’édition, un retour déjà activé est conservé', () => {
    const f = creerFormulaire(true, true);
    assert.equal(f.retour.checked, true);
    assert.equal(f.retour.disabled, false);
});
