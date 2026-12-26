# Énoncés et consoles Python

Ce patch complète modernisation-accueil-annale-v2.patch, sans migration.

## Installation

- Activer le venv puis `python -m pip install -r requirements-enonces.txt`.
- Ajouter la dépendance nh3 au fichier de dépendances réellement utilisé pour la production (ce fichier n'était pas inclus dans le dump), puis reconstruire l'image Docker si nécessaire.
- Installer les fichiers JS/CSS locaux avec `bash scripts/installer_editeurs.sh` (npm requis). L'option `--pyodide` ajoute le moteur expérimental. Les fichiers téléchargés ne font pas partie du patch. Les inclure dans les assets déployés et exécuter collectstatic comme d'habitude.
- Lancer `python manage.py test accueil epreuve --settings=olympiadesnsi.settings_tests` avec les identifiants PostgreSQL de recette.

## Édition

Quill propose les fonctions usuelles, la source HTML reste disponible. Les tableaux et les classes d'encadrés sont mieux conservés dans le mode HTML ; aucun passage par Quill n'est imposé aux anciens énoncés. La prévisualisation est volontairement isolée et ne calcule pas les formules TeX ; le rendu MathJax complet est disponible lors de la visualisation de l'épreuve. L'ancien texte n'est pas réécrit en base spontanément ; le nettoyage intervient au rendu et lors d'une sauvegarde du formulaire. Les images, SVG, iframes et styles arbitraires ne sont pas autorisés. Les balises de code littérales doivent être échappées.

## Recette de la console officielle (Skulpt)

Vérifier sur une épreuve locale : print, plusieurs print, indentation erronée, exception dans une fonction, boucle infinie, interruption manuelle, sauvegarde après changement du code, navigation entre exercices, reprise d'une réponse enregistrée et correction d'une réponse valide. Les bibliothèques Skulpt déjà présentes ne sont pas remplacées ; leur chargement est désormais effectué dans le worker, ce qui doit être validé avec la version locale. Le worker n'est pas une barrière de sécurité contre du code Python arbitraire : ne jamais exécuter automatiquement du code fourni par un tiers.

## Console expérimentale (annale 2025)

Option volontairement désactivée par défaut. Après installation des assets Pyodide :
- Pour une recette **locale**, si Django est sur http://127.0.0.1:8000, ouvrir un second terminal et lancer `python -m http.server 8765 --bind 127.0.0.1 --directory static/console_annale`.
- Dans le terminal Django, définir `export OLYMPIADES_CONSOLE_ANNALE_URL=http://localhost:8765/index.html`, puis démarrer le serveur de développement. (Utiliser des noms d'hôtes distincts pour le site et le pilote.)
- Ouvrir /annales/2025/ et déplier la console. L'interpréteur est téléchargé seulement au premier clic sur Exécuter ; il est réutilisé ensuite. Aucun code candidat n'est envoyé à Django.
- Pour la production, servir uniquement static/console_annale sur une origine dédiée, de préférence un autre site sans cookies partagés ni autorisation CORS vers les API authentifiées. Utiliser HTTPS, ne pas autoriser les redirections vers l'origine Django et configurer la politique frame-src du site si elle existe. Ne pas utiliser http.server en production. Une origine identique est refusée par le chargeur.
- Désactiver l'option en retirant OLYMPIADES_CONSOLE_ANNALE_URL. Aucun effet sur les épreuves officielles. Aucun corrigé privé n'est publié. Les instances de test restent masquées par défaut.


## Éditeur de la console et jeux publics (complément)

- Pour mettre à jour une installation Pyodide existante sans retélécharger le moteur : `bash scripts/installer_editeur_console.sh`.
- Après contrôle des instances historiques (absence de données personnelles et de jeux réutilisés pour des épreuves non publiques), définir `export OLYMPIADES_ANNALE_JEUX_PUBLICS=1` dans le terminal Django. Définir la même variable dans la configuration de production uniquement si cette publication est validée.
- Seule la première instance non vide de chaque exercice avec jeu de test de l'épreuve 2025 close est affichée. Les réponses attendues et les données de participation ne sont pas sélectionnées. La variable à 0 ou absente rétablit la consultation sans instances.
- Recette : vérifier l'exercice 1 (balises visibles littéralement), copier un jeu de test, puis tester Tab, Maj+Tab, Entrée après `def f():`, coloration et exécution dans la console.
