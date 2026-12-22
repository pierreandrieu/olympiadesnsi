(() => {
    const formulaire = document.getElementById('repartition-codes');
    if (!formulaire) return;

    const zones = [...formulaire.querySelectorAll('[data-equipe]')];
    const cartes = new Map(
        [...formulaire.querySelectorAll('[data-code]')].map(carte => [carte.dataset.code, carte])
    );
    const statut = document.getElementById('repartition-etat');
    const maximum = Number(formulaire.dataset.maxEquipe);
    let carteDeplacee = null;

    function actualiserCompteur(zone) {
        const nombre = zone.querySelector('[data-cartes]').childElementCount;
        zone.querySelector('[data-compteur]').textContent = zone.dataset.equipe ? `${nombre} / ${maximum}` : nombre;
    }

    function placer(carte, zone) {
        const origine = carte.closest('[data-equipe]');
        if (origine === zone) return;
        const conteneur = zone.querySelector('[data-cartes]');
        if (zone.dataset.equipe && conteneur.childElementCount >= maximum) {
            statut.textContent = `Cette équipe a déjà ${maximum} codes.`;
            return;
        }

        conteneur.append(carte);
        actualiserCompteur(origine);
        actualiserCompteur(zone);
        statut.textContent = zone.dataset.equipe
            ? `Code ${carte.textContent} associé à ${zone.dataset.identifiant}.`
            : `Code ${carte.textContent} remis sans équipe.`;
    }

    for (const carte of cartes.values()) {
        carte.addEventListener('dragstart', evenement => {
            carteDeplacee = carte;
            statut.textContent = '';
            evenement.dataTransfer.setData('text/plain', carte.dataset.code);
            evenement.dataTransfer.effectAllowed = 'move';
        });
        carte.addEventListener('dragend', () => {
            carteDeplacee = null;
            zones.forEach(zone => zone.classList.remove('repartition-survol'));
        });
    }

    for (const zone of zones) {
        zone.addEventListener('dragover', evenement => {
            if (!carteDeplacee) return;
            evenement.preventDefault();
            evenement.dataTransfer.dropEffect = 'move';
            zone.classList.add('repartition-survol');
        });
        zone.addEventListener('dragleave', evenement => {
            if (!zone.contains(evenement.relatedTarget)) zone.classList.remove('repartition-survol');
        });
        zone.addEventListener('drop', evenement => {
            if (!carteDeplacee) return;
            evenement.preventDefault();
            zone.classList.remove('repartition-survol');
            placer(carteDeplacee, zone);
        });
    }

    formulaire.addEventListener('submit', () => {
        const associations = Object.fromEntries(
            [...cartes].map(([id, carte]) => [id, carte.closest('[data-equipe]').dataset.equipe])
        );
        document.getElementById('associations-codes').value = JSON.stringify(associations);
    });
    formulaire.querySelector('[data-enregistrer]').disabled = false;
})();
