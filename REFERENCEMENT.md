# Référencement des Olympiades

## Configuration

Aucune nouvelle dépendance, migration ni configuration Docker. Le domaine
canonique est par défaut https://ac-versailles.olympiades-nsi.fr.
Si une autre instance publique est créée, elle peut définir dans son .env
`OLYMPIADES_URL_PUBLIQUE=https://autre-domaine.example` (origine HTTPS seule,
sans chemin). En production, DEBUG=False et le proxy doit transmettre
correctement X-Forwarded-Proto. Un autre hôte, HTTP ou DEBUG=True reçoit
noindex pour les pages dynamiques.

Après le déploiement, vérifier :

    curl -I https://ac-versailles.olympiades-nsi.fr/
    curl -s -D - -o /dev/null https://ac-versailles.olympiades-nsi.fr/inscription/olympiades/connexion/
    curl https://ac-versailles.olympiades-nsi.fr/robots.txt
    curl https://ac-versailles.olympiades-nsi.fr/sitemap.xml

La page d'accueil HTTPS doit répondre 200 sans X-Robots-Tag noindex.
La connexion enseignant doit contenir X-Robots-Tag: noindex, nofollow.
Le sitemap ne contient que les routes éditoriales publiques. L'annale 2025
n'est incluse que si son sujet est unique et clos.

## Google Search Console

Après validation DNS et déploiement, dans Sitemaps soumettre
https://ac-versailles.olympiades-nsi.fr/sitemap.xml. Inspecter l'URL de l'accueil
et celle du sujet 2025 et demander leur indexation. L'inclusion et l'ordre
des résultats restent à la discrétion du moteur.

## Maintenance

PAGES_PUBLIQUES, dans olympiadesnsi/referencement.py, centralise les titres,
les descriptions et la liste des routes autorisées. Le titre de l'accueil
et des nouveautés est à actualiser au changement d'édition. Vérifier la
disponibilité réelle de toute nouvelle page avant de l'ajouter.
Les métadonnées Open Graph sont textuelles, sans nouvelle image.
Ne pas mettre de données privées dans cette liste.

robots.txt laisse les robots lire les directives noindex. Ces directives
ne sont pas une mesure de sécurité : aucune protection d'accès ne doit
être retirée. Les contenus privés demeurent protégés par les mécanismes
d'authentification et d'autorisation existants. Aucun traceur n'est ajouté.

## Tests

    python manage.py test accueil.test_accueil.test_referencement --settings=olympiadesnsi.settings_tests

Puis exécuter la suite de tests habituelle.
