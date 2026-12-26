// La configuration existe avant que le moteur et ses extensions soient prêts.
// Ce délai ne bloque pas la page : seuls les rendus mathématiques attendent.
let signalerMathJaxPret;
let delaiMathJax;
window.mathJaxPret = new Promise(resolve => {
    signalerMathJaxPret = resolve;
    delaiMathJax = setTimeout(() => resolve(false), 15000);
});

window.MathJax = {
    loader: {load: ["ui/safe"]},
    options: {safeOptions: {allow: {URLs: "none", classes: "none", cssIDs: "none", styles: "none"}}},
    startup: {
        ready() {
            try {
                MathJax.startup.defaultReady();
                MathJax.startup.promise.then(
                    () => {
                        clearTimeout(delaiMathJax);
                        signalerMathJaxPret(true);
                    },
                    erreur => {
                        clearTimeout(delaiMathJax);
                        console.warn("Initialisation de MathJax incomplète.", erreur);
                        signalerMathJaxPret(false);
                    },
                );
            } catch (erreur) {
                clearTimeout(delaiMathJax);
                console.warn("Initialisation de MathJax impossible.", erreur);
                signalerMathJaxPret(false);
            }
        },
    },
    tex: {
        inlineMath: [['$', '$'], ['\\(', '\\)']]
    },
    svg: {
        fontCache: 'global'
    }
};