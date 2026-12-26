document.addEventListener("DOMContentLoaded", () => {
    const panneau = document.querySelector("[data-console-annale]");
    if (!panneau) return;
    panneau.addEventListener("toggle", () => {
        const emplacement = panneau.querySelector("[data-console-emplacement]");
        if (!panneau.open || emplacement.hasChildNodes()) return;
        try {
            const url = new URL(panneau.dataset.consoleAnnale);
            if (!["http:", "https:"].includes(url.protocol) || url.origin === location.origin)
                throw new Error("Un hébergement indépendant est requis.");
            const iframe = document.createElement("iframe");
            iframe.title = "Console Python d'entraînement";
            iframe.src = url.href;
            iframe.setAttribute("sandbox", "allow-scripts allow-same-origin");
            iframe.referrerPolicy = "no-referrer";
            iframe.className = "w-100 border rounded";
            iframe.style.height = "620px";
            emplacement.appendChild(iframe);
        } catch (erreur) {
            emplacement.textContent = "Console expérimentale indisponible.";
        }
    });
});
