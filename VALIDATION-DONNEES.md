# Validation de la notice sur la gestion des données

La page /donnees-personnelles/ décrit le fonctionnement constaté dans le code.
Elle est expressément provisoire tant que les éléments institutionnels n'ont
pas été renseignés et validés. Ce document est une liste de vérification pour
les organisateurs et le délégué à la protection des données (DPD), pas une
déclaration de conformité. Rien n'est déduit des mentions de Générations Lycées.

## À confirmer avec les académies

- Identifier le ou les responsables du traitement, les contacts institutionnels
  et le DPD compétent ; préciser les responsabilités selon les académies.
- Fixer les finalités et bases juridiques de l'inscription, de l'évaluation,
  du suivi enseignant, des annales et de la sécurité. Vérifier la nécessité
  des informations collectées et les conditions du suivi des mineurs.
- Confirmer l'hébergement réel de l'édition 2027 (prestataire, pays/site),
  les intervenants autorisés, la messagerie, les sauvegardes et les éventuels
  transferts hors de l'Espace économique européen et leurs garanties.
  Le VPS OVHcloud est situé à Gravelines (France), et PostgreSQL y fonctionne localement. Les courriels utilisent les messageries académiques. Confirmer l’entité contractuelle, les services de sauvegarde éventuels et les transferts.
- Déterminer les durées, notamment comptes élèves/enseignants, inscriptions,
  copies, brouillons, associations, journaux, sessions, exports et sauvegardes.
  Définir les purges et leur mise en œuvre ; le patch ne configure aucune purge.
- Confirmer les procédures d'accès, rectification, effacement, limitation,
  opposition et portabilité lorsqu'elles sont applicables. Identifier les
  canaux adaptés, notamment pour les élèves mineurs et leurs représentants.
- Vérifier les habilitations effectives, les accès administrateur, la rotation
  des sauvegardes et les journaux côté proxy. Le portail enseignant ne montre
  pas les copies, mais les personnes administrant les données peuvent y accéder.
- Vérifier la notice avant collecte des données, y compris les informations
  éventuellement collectées hors plateforme par les enseignants.
- Examiner avec le DPD la nécessité d'une analyse d'impact et l'inscription
  du traitement au registre. Valider aussi les mentions légales institutionnelles.

Référence : article 13 du RGPD, texte disponible sur
https://www.cnil.fr/fr/reglement-europeen-protection-donnees/chapitre3

## Proposition de conservation à discuter

Pour les comptes et les informations d'inscription des enseignants, privilégier
une conservation liée à l'utilisation du compte et à la préparation des éditions
suivantes, avec une revue périodique des comptes inactifs et anciennes inscriptions.
Ne pas conserver indéfiniment par défaut dans la seule attente d'une demande.
Pour les travaux, résultats et données techniques, fixer les durées propres à
chaque usage. Il est proposé d'examiner les demandes de suppression liées à une
participation dès six mois après la passation de l'épreuve, sans limiter les
droits RGPD qui peuvent être exercés à tout moment. Organiser concrètement le
traitement des demandes, sans supprimer des documents soumis à une obligation
de conservation ou d'archivage.

Les copies quotidiennes et horaires pendant le concours sont prévues pour 31 jours glissants (voir SAUVEGARDES.md).
La durée des éventuelles sauvegardes de l'hébergeur et le stockage hors VPS
doivent être vérifiés. Les autres purges de données ne sont pas automatisées.

La gestion technique est assurée par Pierre Andrieu. Le fait de gérer seul le
serveur ne permet pas de déduire qu'il est juridiquement responsable du traitement.
Pour le concours académique, identifier l'organisme qui détermine les finalités
et moyens et le DPD qui le couvre. La mission d'intérêt public est indiquée dans la notice provisoire ; confirmer le cadre institutionnel et le texte qui la fonde. Pierre Andrieu est le référent opérationnel pour la gestion des données. Le DPD académique existant doit être identifié, sans désigner un DPD propre au concours.
Après validation, reprendre explicitement les modalités retenues dans
OLYMPIADES_DONNEES_CONSERVATION (y compris les demandes de suppression).

## Configuration de la page

Dans le .env de l'instance, renseigner des textes publics, sans secrets.
Les valeurs ci-dessous ne sont que des exemples de clés, pas des informations
à publier. Les textes sont échappés automatiquement par Django.

    OLYMPIADES_DONNEES_RESPONSABLE=
    OLYMPIADES_DONNEES_DPD=
    OLYMPIADES_DONNEES_HEBERGEMENT=
    OLYMPIADES_DONNEES_PRESTATAIRES=
    OLYMPIADES_DONNEES_BASES=
    OLYMPIADES_DONNEES_CONSERVATION=
    OLYMPIADES_DONNEES_DATE=
    OLYMPIADES_DONNEES_VALIDEE=0
    OLYMPIADES_DONNEES_SAUVEGARDES_ACTIVES=0

Renseigner les usages et les durées dans des phrases précises, non des valeurs
génériques. Une fois la notice relue par les responsables compétents, passer
VALIDEE à 1. Le bandeau provisoire ne disparaît que si toutes les informations
sont renseignées ET la validation est activée. Faire cette validation avant la
mise en service auprès des élèves, en complétant la notice si nécessaire.
