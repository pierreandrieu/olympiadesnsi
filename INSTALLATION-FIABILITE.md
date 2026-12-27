# Fiabilisation des postes élèves

## Préparer puis déployer

Sur le poste de développement, avec Node.js/npm :

    bash scripts/installer_ressources_client.sh
    bash scripts/installer_editeurs.sh
    bash scripts/verifier_ressources_client.sh
    git status --short -- static/

Le premier script installe les bibliothèques et compile les deux fichiers JS
compatibles de l'épreuve. Le relancer après modification des sources JavaScript
de l'épreuve ou des versions de bibliothèques. Le second script n'est nécessaire
que pour une première installation ou une mise à jour de Quill/DOMPurify.
Le vérificateur doit réussir avant chaque déploiement.

Versionner les ressources de static/ (y compris les fichiers vendor, les fichiers
.compat.js et les licences), puis committer et pousser. Ne pas versionner
node_modules, staticfiles ni les ressources Pyodide de l'ancien prototype.
Le VPS n'a pas besoin de npm et les navigateurs n'ont pas besoin de CDN.

Sur le VPS, après sauvegarde et contrôle de la configuration :

    bash scripts/deploy.sh

Le script récupère Git, contrôle les ressources, génère la version statique,
construit l'image Docker, vérifie Django, sauvegarde PostgreSQL avant les migrations,
exécute les migrations et relance le site. Le Dockerfile existant exécute
collectstatic au démarrage avant Gunicorn. Aucun téléchargement npm sur le VPS.
Ne pas supprimer les protections du proxy académique.

## Recette

- /diagnostic/ sur un poste élève, dans chaque établissement.
- Vérifier une annale authentifiée : connexion, chronomètre, saisie, exécution,
  interruption d'une boucle infinie, rechargement, soumission.
- Tester le mode simplifié, avec et sans JavaScript.
- Tester la restauration du brouillon dans un nouvel onglet et après fermeture
  de l'ancien onglet. La sauvegarde en base est séparée de la soumission officielle.
- Tester deux onglets : une révision obsolète est refusée, et le brouillon local
  reste disponible si le stockage est autorisé.
- En production DEBUG=False : consulter une URL inexistante et un lien professeur
  expiré ; ne pas désactiver CSRF ou baisser la sécurité TLS.
- Un proxy peut générer ses propres pages d'erreur, que Django ne contrôle pas.

## Tests navigateur (facultatifs, sur poste de développement)

    npm install --prefix /tmp/olympiades-playwright playwright@1.51.1
    /tmp/olympiades-playwright/node_modules/.bin/playwright install chromium firefox
    NODE_PATH=/tmp/olympiades-playwright/node_modules node tests/navigateurs/test_diagnostic.cjs

Pour Microsoft Edge, si Edge est déjà installé sur le poste de test :

    NAVIGATEURS=edge NODE_PATH=/tmp/olympiades-playwright/node_modules node tests/navigateurs/test_diagnostic.cjs

BASE_URL permet de tester une préproduction. Playwright utilise réellement Edge
avec le canal msedge ; Chromium n'est pas un substitut à la vérification des
restrictions académiques. Ces tests vérifient la page publique et les requêtes
vers des domaines tiers, pas l'intégralité d'une épreuve authentifiée.
