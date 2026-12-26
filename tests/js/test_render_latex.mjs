import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';

const source = await readFile(new URL('../../static/js/affichage_exercices/render_latex.js', import.meta.url), 'utf8');
const {renderLatex} = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

function creerConteneur() {
    globalThis.document = {createElement: () => ({isConnected: true})};
    return {enfants: [], appendChild(element) { this.enfants.push(element); }};
}

test('MathJax absent : HTML inséré sans exception', async () => {
    globalThis.window = {};
    const conteneur = creerConteneur();
    const rendu = renderLatex('<b>Énoncé</b>', conteneur);
    assert.equal(conteneur.enfants[0].innerHTML, '<b>Énoncé</b>');
    await rendu;
});

test('MathJax retardé : rendu après initialisation, sans bloquer le HTML', async () => {
    let signaler;
    let appels = 0;
    globalThis.window = {MathJax: {}, mathJaxPret: new Promise(r => { signaler = r; })};
    const conteneur = creerConteneur();
    const rendu = renderLatex('$x^2$', conteneur);
    assert.equal(conteneur.enfants[0].innerHTML, '$x^2$');
    await Promise.resolve();
    assert.equal(appels, 0);
    window.MathJax.typesetPromise = async elements => {
        assert.equal(elements[0], conteneur.enfants[0]);
        appels++;
    };
    signaler(true);
    await rendu;
    assert.equal(appels, 1);
});

test('Échec du moteur : le prochain exercice peut être rendu', async () => {
    globalThis.window = {mathJaxPret: Promise.resolve(true), MathJax: {
        typesetPromise: async () => { throw new Error('Échec simulé'); },
    }};
    await renderLatex('$a$', creerConteneur());
    let appels = 0;
    window.MathJax.typesetPromise = async () => { appels++; };
    await renderLatex('$b$', creerConteneur());
    assert.equal(appels, 1);
});

test('Exercice quitté pendant le chargement : pas de rendu du DOM détaché', async () => {
    let appels = 0;
    globalThis.window = {mathJaxPret: Promise.resolve(true), MathJax: {
        typesetPromise: async () => { appels++; },
    }};
    const conteneur = creerConteneur();
    const rendu = renderLatex('$a$', conteneur);
    conteneur.enfants[0].isConnected = false;
    await rendu;
    assert.equal(appels, 0);
});
