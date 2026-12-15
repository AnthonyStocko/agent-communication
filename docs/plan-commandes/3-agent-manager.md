# Plan — agent-manager (agent chef)

**Proposé, rien n'est développé** avant ta validation.

## Rôle visé

L'agent chef reste le seul intermédiaire.
- Il sert les commandes de l'agent communication à l'agent Instagram.
- Il reçoit le séjour demandé par un établissement et l'inscrit au calendrier sans confirmation.
- Il n'envoie jamais de requête à l'agent Instagram.

## Changements

1. **`promotion.py`** :
   - `CHAMPS_SERVIS` gagne `sorte`, `region` et `etablissement`.
   - Les stories sont servies comme les publications : réseau Instagram, ni refusées ni publiées, de J à J+14.
   - Le point du matin prépare la semaine suivante comme aujourd'hui, stories comprises : `preparer_semaine`
     compte à part les créneaux de stories vides et les demande avec `formats=["story"]`, les autres sans story.
2. **Nouvelle route `POST /agent/instagram/etablissement`** (`HUB_TOKEN`, `app.py` → `promotion.inscrire_etablissement`
   → `communication.inscrire_etablissement`), **sans « oui »** :
   - Corps borné : nom et commune (120 caractères au plus), identifiant du brouillon. Corps invalide → 400.
   - Ces valeurs viennent d'un tiers : elles ne vont ni au modèle, ni dans le journal, ni dans un message d'erreur.
   - `PROMOTION_MONGUIDE=0` → refus.
   - 5 inscriptions par jour au plus, pour éviter un emballement.
   - Notification courte au téléphone : « Séjour d'un établissement inscrit au <date> : brouillon à approuver
     dans l'agent Instagram ».
3. **`chef.py`** : la liste des exceptions sans confirmation (commentaire vers la ligne 823) cite ce cas.
4. **`requirements.txt`** : épingler le nouveau commit d'agent-communication après sa fusion.
5. **ARCHITECTURE.md** (textes exacts dans `4-textes-exacts.md`) et **DECISIONS.md** (décision datée).

## Tests

- Route : jeton absent → 401, corps invalide → 400, interrupteur coupé, quota, inscription sans confirmation,
  aucun contenu de tiers dans une erreur.
- Champs servis : `sorte` et stories servies.

## Vérification d'AGENT_URL (agent-dev) — résultat

- **Présent et non vide** : dans les exécutions de `developpeur.yml`, l'étape le montre masqué (`***`). GitHub ne
  masque qu'une valeur non vide ; un secret absent ou vide s'afficherait vide.
- **Niveau dépôt** : le job ne déclare pas `environment:` et le dépôt n'a aucun environnement (API : 0). Le compte
  est personnel, donc sans secrets d'organisation. Un secret d'un autre dépôt n'est pas lisible. Le niveau dépôt
  est donc le seul possible.
  Limite : le jeton `gh` de ce run ne peut pas lister les secrets (403). Cette conclusion vient des exécutions,
  pas de la liste.
- **Exposé** : dans l'`env:` de l'étape « Travail de l'agent développeur », la seule qui l'utilise
  (`travail.py` : contexte et compte rendu).
- **Cause du 503** : jusqu'au 25/11, les appels réussissaient. Ils échouent depuis le 26/11, jour du passage de
  l'agent chef de Render au serveur P2 : 403 les 26-27/11, puis 503 à chaque exécution, y compris le 15/12.
  L'agent chef lui-même ne renvoie jamais 503 sur `/agent/dev/*`, et le serveur P2 n'est pas exposé sur Internet.
  Conclusion : AGENT_URL pointe très probablement encore vers l'ancienne adresse Render.
- **Effet** : les comptes rendus arrivent quand même, car l'agent chef les relit dans l'artefact `rapport`. Le
  contexte (`/agent/dev/contexte`) est en revanche perdu à chaque travail depuis le 26/11.
- **Correctif, à ta décision** (aucun secret modifié ici) :
  1. Dans la console Tailscale, autoriser `tag:agent-dev` vers `serveur-agents:8443`. Cela élargit son accès
     réseau : aujourd'hui, il ne joint que l'API en lecture de l'agent devops.
  2. Remplacer AGENT_URL par `https://serveur-agents.<réseau>.ts.net:8443` (carte « Configuration », publiée sur
     GitHub).

  Aucun changement de workflow n'est nécessaire : l'étape Tailscale existe déjà.

## Hors code (toi)

- Tailscale : `tag:agent-instagram` vers le port 8443 seulement. `tag:agent-dev` selon ta décision.
- `HUB_URL` de l'agent Instagram, et les secrets Tailscale de ses workflows.
- serveur-agents : rien à changer. Le port 8443 est déjà servi ; cron, ports et variables restent tels quels.

## Ordre de livraison

1. agent-communication.
2. agent-manager (épingle du commit et nouvelle route).
3. Réglages Tailscale et `HUB_URL`.
4. Agent Instagram : lecture des commandes, puis arrêt des sujets et stories choisis seul.
