# Sauvegarder la base des Olympiades

Le script produit un export cohérent de la base PostgreSQL utilisée par Django,
au format custom de pg_dump, alors que le service continue à fonctionner.
Il ne sauvegarde pas les autres bases du serveur, Redis, les fichiers de
configuration ni les secrets de déploiement.

## Mise en place sur le VPS

Depuis le dépôt des Olympiades :

    bash scripts/sauvegarder_base.sh

Par défaut, les archives sont dans $HOME/sauvegardes-olympiades, hors du dépôt,
avec des permissions réservées à l'utilisateur qui exécute la sauvegarde.
Le compte doit avoir accès à Docker Compose. Les outils PostgreSQL du
conteneur db sont utilisés, donc rien à installer sur l'hôte pour PostgreSQL.

Le script lit le nom de la base dans le conteneur web. Si ce dernier est
arrêté, fournir explicitement le nom vérifié de la base, par exemple :

    OLYMPIADES_BASE_SAUVEGARDE=olympiadesnsi bash scripts/sauvegarder_base.sh

Ne pas utiliser les noms de bases d'un autre projet. Si le mot de passe
PostgreSQL a changé, vérifier les paramètres du conteneur db avant de relancer.
Ne jamais copier ces archives dans static/, des fichiers publics ou Git.

## Automatiser les sauvegardes

Après un premier lancement réussi, récupérer le chemin absolu du dépôt (pwd)
et celui du dossier de sauvegarde. Dans crontab -e, ajouter une seule ligne
(en remplaçant les chemins par les chemins réels) :

    15 * * * * /bin/bash /chemin/vers/olympiadesnsi/scripts/sauvegarde_planifiee.sh >> /home/UTILISATEUR/sauvegardes-olympiades/sauvegarde.log 2>&1

Supprimer l'ancienne ligne quotidienne si elle avait été ajoutée. Le script
est appelé toutes les heures mais n'effectue une copie qu'à 03:15 (heure de
Paris) hors concours. Le jour et l'heure sont calculés dans le script.
Le VPS doit avoir un fuseau dont le décalage minute est identique à Paris
(par exemple UTC ou Europe/Paris).

Une fois les dates confirmées, ajouter ces deux variables en tête de la
crontab (dates indicatives, à adapter) :

    OLYMPIADES_CONCOURS_DEBUT=2027-04-21
    OLYMPIADES_CONCOURS_FIN=2027-04-23

Pendant ces trois journées, une sauvegarde par heure (à :15), nuit comprise.
Sans ces variables, seules les sauvegardes quotidiennes sont effectuées.
Pour ne pas dépendre du service web, il est possible d'ajouter
OLYMPIADES_BASE_SAUVEGARDE=olympiadesnsi à la crontab, après avoir vérifié
le nom réel de la base. Le script deploy.sh fait également une copie avant
les migrations.

Le script refuse les exécutions concurrentes et ne publie qu'une archive
complète, vérifiée. Après une sauvegarde réussie, les archives âgées de plus
de 31 jours sont supprimées (rotation glissante, toutes les archives horaires
sont conservées pendant ce délai). Les copies précédentes restent intactes
en cas d'échec. Vérifier la date, la taille et le journal ; aucun envoi de
notification automatique n'est installé. Surveiller l'espace disque et la
taille du journal.

Une fois l'automatisation et une restauration d'essai vérifiées, ajouter à
.env (puis recréer le service web pour prendre en compte la variable) :

    OLYMPIADES_DONNEES_SAUVEGARDES_ACTIVES=1

Ne pas activer ce paramètre avant que les sauvegardes tournent réellement.

## Vérifier la restauration sans modifier la production

Depuis le VPS, choisir une archive explicitement. Les commandes suivantes
utilisent un conteneur PostgreSQL 16 indépendant, sans volume partagé, sans
port publié et sans réseau. Il est supprimé à la fin de la vérification.
Le mot de passe temporaire est uniquement pour l'instance jetable.

    sauvegarde="$HOME/sauvegardes-olympiades/olympiades-AAAAMMJJTHHMMSSZ.dump"
    test -s "$sauvegarde"
    conteneur="olympiades-test-restauration-$(date +%s)"
    docker run -d --rm --name "$conteneur" --network none \
        -e POSTGRES_PASSWORD=test-local-uniquement postgres:16
    # Attendre le lancement complet de PostgreSQL :
    docker exec "$conteneur" pg_isready -h 127.0.0.1 -U postgres
    # Répéter la vérification ci-dessus si le serveur n'est pas encore prêt.
    docker exec "$conteneur" createdb -U postgres restauration_test
    docker exec -i "$conteneur" pg_restore -U postgres --exit-on-error \
        --no-owner --no-acl --dbname=restauration_test < "$sauvegarde"
    docker exec "$conteneur" psql -U postgres -d restauration_test -c '\dt'
    docker stop "$conteneur"

Vérifier que pg_restore se termine sans erreur. Supprimer le conteneur
d'essai même en cas d'échec. Ne jamais substituer le conteneur de production
à celui de ce test, ni restaurer pendant une épreuve sans procédure planifiée.

## Copie chiffrée manuelle sur un poste indépendant

Sur le VPS, relever le nom exact d'une archive validée :

    ls -lh "$HOME/sauvegardes-olympiades/"*.dump

Sur le poste de développement (GnuPG et SSH), adapter les deux paramètres,
puis exécuter :

    (
        set -euo pipefail
        umask 077
        serveur="UTILISATEUR@VPS"
        archive="olympiades-AAAAMMJJTHHMMSSZ.dump"
        dossier="$HOME/sauvegardes-olympiades-chiffrees"
        mkdir -p -m 700 "$dossier"
        chmod 700 "$dossier"
        temporaire=$(mktemp -d "$dossier/.copie-XXXXXXXX")
        trap 'rm -rf -- "$temporaire"' EXIT
        ssh "$serveur" "cat \"\$HOME/sauvegardes-olympiades/$archive\"" |
            gpg --symmetric --cipher-algo AES256 --output "$temporaire/$archive.gpg"
        gpg --decrypt "$temporaire/$archive.gpg" >/dev/null
        ln -- "$temporaire/$archive.gpg" "$dossier/$archive.gpg"
    )

Le mot de passe de chiffrement est demandé par GnuPG : le choisir robuste et
le conserver séparément dans un gestionnaire de mots de passe autorisé.
SSH protège le transfert et aucune archive en clair n'est écrite sur le poste.
Ne pas conserver les copies hors VPS au-delà de la durée validée sans raison
documentée (les supprimer manuellement). Tester la restauration avec une
archive déchiffrée en flux dans un PostgreSQL isolé, jamais sur la production.
Le stockage sur un poste personnel doit être autorisé par l'organisation.

## Limites

- 31 jours de rotation locale ne protègent pas d'une perte du VPS.
- Une sauvegarde quotidienne peut laisser perdre les travaux de la journée
  depuis la dernière copie. La fréquence horaire pendant le concours réduit
  ce délai ; surveiller l'espace disque et la charge.
- Prévoir idéalement une copie chiffrée hors VPS, sur un support indépendant
  autorisé par l'organisation. Vérifier aussi les conditions des éventuelles
  sauvegardes OVH et leurs durées.
- Conserver séparément et de manière sécurisée les fichiers de déploiement
  et secrets nécessaires à la reconstruction de l'instance. Le code et les
  ressources statiques versionnées sont récupérables par Git.
- Après une suppression de données, les anciennes copies restent jusqu'à leur
  rotation ; si une ancienne sauvegarde est restaurée, ne pas réintroduire
  durablement des données supprimées (réappliquer les suppressions).
