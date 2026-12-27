# Énoncés et consoles Python

## Poste de développement

La dépendance nh3 figure dans requirements.txt (utilisé aussi par Docker).
Pour mettre à jour le venv : `python -m pip install -r requirements.txt`.

L'éditeur Quill et son filtre DOMPurify sont installés avec
`bash scripts/installer_editeurs.sh`. Utiliser npm sur le poste de développement
seulement. Voir INSTALLATION-FIABILITE.md pour les ressources locales et le JS
compatible. Versionner les fichiers créés dans static/ et pousser avant de déployer.

## Édition

Quill propose les fonctions usuelles, la source HTML reste disponible. Les tableaux
et les classes d'encadrés sont mieux conservés dans le mode HTML ; aucun passage par
Quill n'est imposé aux anciens énoncés. La prévisualisation est isolée ; le rendu
MathJax complet est disponible lors de la visualisation de l'épreuve. L'ancien texte
n'est pas réécrit en base spontanément ; le nettoyage intervient au rendu et lors
d'une sauvegarde du formulaire. Les images, SVG, iframes et styles arbitraires ne
sont pas autorisés. Les balises de code littérales doivent être échappées.

## Console Python des épreuves

Skulpt reste le moteur des épreuves officielles et des annales avec connexion.
Tester print, indentation erronée, exception, boucle infinie, interruption manuelle,
rechargement et reprise du brouillon, navigation et soumission d'une réponse.
Le worker ne constitue pas une barrière de sécurité contre du code Python arbitraire.

## Sujet public de 2025

La page /annales/2025/ est une consultation sans connexion ni exécution Python.
L'ancien prototype Pyodide n'est plus proposé et n'est pas nécessaire au concours.
Ne pas installer l'option --pyodide ni lancer installer_editeur_console.sh.
Retirer OLYMPIADES_CONSOLE_ANNALE_URL de la configuration si elle avait été définie.

Après contrôle des instances historiques (absence de données personnelles et de jeux
réutilisés pour des épreuves non publiques), OLYMPIADES_ANNALE_JEUX_PUBLICS=1
permet d'afficher une instance non vide par exercice. Les réponses attendues
et les données de participation ne sont pas sélectionnées. La variable à 0 ou
absente rétablit la consultation sans instances.
