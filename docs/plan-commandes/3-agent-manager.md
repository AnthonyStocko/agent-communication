# Plan — agent-manager (agent chef)

**Proposé, rien n'est développé** avant ta validation. Textes exacts : `4-textes-exacts.md` (B).

## Rôle visé

Seul intermédiaire : il sert les commandes de l'agent communication à l'agent Instagram, montre et fait choisir
les 9 prochains posts au tableau de bord, et inscrit sans confirmation le séjour d'un établissement. Il n'envoie
jamais de requête à l'agent Instagram.

## Changements

1. **`promotion.py`** :
   - Le point du matin complète les **9 prochains créneaux** du fil (2 idées par créneau, lots de 10 idées, au
     plus 2 générations par matin), stories comprises (`formats=["story"]`, à part).
   - Il retient d'office la première idée des créneaux à J-2 sans choix, et le dit dans le point du matin.
   - La route des idées ne sert que l'idée **choisie** de chaque créneau, de J jusqu'au 9e créneau à venir
     (21 jours au moins), pour que le lot de 9 y tienne quelle que soit la fréquence.
   - `CHAMPS_SERVIS` gagne `theme`, `angle`, `style_visuel`, `type_accroche`, `structure`, `region`,
     `etablissement`.
2. **Tableau de bord, nouvelle carte « Mon guide : 9 prochains posts »** (routes de session
   `GET /api/communication/apercu`, `POST /api/communication/choix`, `POST /api/communication/refus`) :
   - grille de 9 cases dans l'ordre de publication : date, heure, et les **2 idées au choix** (5 critères,
     région, accroche, début du texte, appel à l'action) ;
   - « Choisir » sur l'une des deux : le formulaire envoyé vaut confirmation, comme la carte « Configuration » ;
     un choix contraire aux règles est refusé avec la règle en cause ;
   - **« Trop ressemblant »** : refus en un clic avec ce motif ; « Refuser… » avec un motif court (80 caractères) ;
     deux idées refusées : bouton « 2 nouvelles idées » (génération, le clic vaut « oui ») ;
   - état des règles de variété sur les 9 (chaque règle : respectée ou non, et où) ;
   - « Valider ces 9 choix » : fixe le lot de validation, rendu ensuite chez l'agent Instagram.

   Aucune image ici : les rendus restent chez l'agent Instagram (lecture seule de ce côté). Dans la discussion,
   « montre les 9 prochains posts » donne le même aperçu, en lecture seule.
3. **Route `POST /agent/instagram/etablissement`** (`HUB_TOKEN` ; `app.py` → `promotion.inscrire_etablissement`
   → `communication.inscrire_etablissement`), **sans « oui »** : nom et commune (120 caractères au plus),
   identifiant du brouillon ; corps invalide → 400 ; `PROMOTION_MONGUIDE=0` → refus ; 5 par jour au plus ;
   valeurs jamais envoyées au modèle, au journal ni dans une erreur ; notification courte au téléphone.
4. **Carte « Configuration » > Agent Instagram** : alerte si `HUB_URL` ou `HUB_TOKEN` manque sur GitHub (noms
   seulement). `HUB_TOKEN` y est déjà publié d'office avec le reste (`valeurs_servies`) : rien d'autre à coder.
5. **`chef.py`** : la liste des exceptions sans confirmation (vers la ligne 823) cite l'inscription et le choix
   d'office à J-2 ; `COMMUNICATION_VUES` gagne la vue `apercu` (lecture seule).
6. **`requirements.txt`** (commit d'agent-communication épinglé), **ARCHITECTURE.md** (annexe B), **DECISIONS.md**.

## Tests

- Promotion : 9 créneaux complétés, 2 idées chacun, choix d'office à J-2, seule l'idée choisie servie, nouveaux
  champs servis.
- Carte : aperçu, choix accepté ou refusé (règle citée), « trop ressemblant », sans session → 401.
- Établissement : 401, 400, interrupteur coupé, quota, aucun contenu de tiers dans une erreur.

## AGENT_URL d'agent-dev (vérifié à la demande précédente)

Présent, non vide, au niveau du dépôt, exposé à la seule étape « Travail de l'agent développeur ». Les appels
échouent depuis le 26/11 (passage de Render au serveur P2) : AGENT_URL vise très probablement encore Render. Les
comptes rendus arrivent quand même (artefact `rapport`), mais le contexte est perdu. Correctif, à ta décision :
autoriser `tag:agent-dev` vers `serveur-agents:8443` dans Tailscale, puis AGENT_URL =
`https://serveur-agents.<réseau>.ts.net:8443` (carte « Configuration »). Aucun workflow à changer.

## Hors code (toi)

- Tailscale : `tag:agent-instagram` vers le port 8443 seulement ; `tag:agent-dev` selon ta décision.
- Agent Instagram : `HUB_URL` à saisir, puis « Publier sur GitHub » (publie aussi `HUB_TOKEN`) ; secrets
  Tailscale de ses workflows.
- serveur-agents : rien à changer (port 8443 déjà servi ; cron, ports et variables inchangés).

## Ordre de livraison

1. agent-communication. 2. agent-manager (épingle, carte, route). 3. Tailscale, `HUB_URL`, publication.
4. Agent Instagram : commandes, gabarits, lot de validation ; puis, après ta validation du lot, arrêt des
   sujets et stories choisis seul.
