# Plan — mon-guide-agent-instagram

**Proposé, rien n'est développé** avant ta validation.

## Rôle visé

L'agent Instagram exécute les commandes de l'agent communication, qu'il lit chez l'agent chef
(`GET /agent/instagram/idees`, `HUB_TOKEN`). Il ne choisit plus de sujet et ne crée plus de story de lui-même.

Il garde le reste (moteur, rendu, contrôles, brouillon, « Approuver », messages privés, veille, statistiques).

## Préalable bloquant

Aujourd'hui, le lien avec l'agent chef ne fonctionne pas. Dans le journal d'ig-plan du 15/12, `HUB_URL` est vide.
De plus, l'agent chef n'est joignable que par Tailscale.

Ce qu'il faut faire :
- **Workflows** : relier `ig-plan.yml` et `ig-messages.yml` au réseau Tailscale. Même étape qu'agent-dev : nœud
  éphémère `tag:agent-instagram`, autorisé dans la console Tailscale vers le seul port 8443 de serveur-agents.
- **Secrets** : renseigner `HUB_URL` avec `https://serveur-agents.<réseau>.ts.net:8443`.
- **Qui le fait** : agent-dev ne peut pas écrire dans `.github/`. C'est donc toi, ou l'agent chef. Les secrets
  Tailscale passent par sa carte « Configuration » ; ils sont à déclarer dans `config.schema.json`.
- Les Edge Functions ne joignent pas Tailscale : tout appel à l'agent chef part d'un workflow.

## Changements

1. **ig-plan** : `sujet.ts` n'est plus utilisé. ig-plan lit les commandes (`_shared/agent-chef.ts`, nouvelle
   fonction `lireCommandes`).
   - Un brouillon par commande (colonne `commande_id` unique, par migration), à la date et l'heure de la commande.
   - Commandes illisibles (`HUB_URL` absent, agent chef injoignable, réponse invalide) : aucun brouillon, une
     ligne de journal et une alerte. Aucun repli sur un sujet choisi seul.
2. **Selon la sorte de la commande** :
   - `sejour` : séjour du moteur sur la destination imposée.
   - `lieu_meconnu` : un lieu tiré du séjour du moteur, parmi les catégories Petit patrimoine, Point de vue,
     Producteur ou Espace naturel. Le texte dit « à découvrir », jamais « méconnu » appuyé sur un chiffre.
   - `bar_cafe` : un lieu « Bar et café » du séjour du moteur (à vérifier : le moteur doit pouvoir le demander ;
     sinon la commande échoue avec une raison claire).
   - `fonctionnalite` et `coulisses` : captures fournies, `assets/captures/<clé>.png`.
   - `etablissement` : rattachée au brouillon déjà préparé (point 6).

   Lieu absent du séjour : le brouillon passe en `failed` avec sa raison. Aucun lieu n'est jamais inventé.
3. **Texte** : la commande donne l'angle, l'accroche et l'appel à l'action ; la rédaction les adapte au séjour réel.
   - Contrôle en code (`redaction.ts`) : tout nombre de la légende, des diapositives et des stories doit venir des
     données du séjour (horaires, durées, nombre de jours ou d'étapes, distances) ou de la commande, elle-même
     contrôlée sur le profil.
   - Sinon : une nouvelle demande, puis `failed`.
4. **Stories** : migration qui met `stories.actif` à `false`. `stories.ts` ne crée une story que pour une commande
   `format = story` (extrait, sondage, coulisses), au jour et à l'heure de la commande. Les gabarits actuels sont
   gardés.
5. **Diversité** : `regles.diversite` et `ig-calendar-sync` ne servent plus à choisir, seulement à contrôler. Une
   commande contraire à la règle des 60 jours est refusée, avec une ligne de journal. Les créneaux viennent des
   commandes.
6. **Établissement** (workflow `ig-messages`) : une fois le séjour et le brouillon préparés, comme aujourd'hui :
   - l'agent envoie `POST /agent/instagram/etablissement` avec le nom et la commune trouvés par le moteur et
     l'identifiant du brouillon ;
   - l'agent chef l'inscrit au calendrier sans confirmation ;
   - la commande `etablissement` revient par la route des idées et se rattache au brouillon existant : pas de
     second brouillon.

   Traité dans l'Edge Function (IA autre que Claude Code) : signalé au passage suivant d'ig-plan. Le texte du
   message privé n'est jamais envoyé. « Approuver » et « Valider la réponse » restent exigés.
7. **Documentation et contrôles** :
   - README : « Du sujet au brouillon », « Stories ».
   - PRINCIPES.md : ajout explicite, texte dans `4-textes-exacts.md`.
   - `verifier-principes.mjs` : vérifie l'absence de toute adresse ou de tout appel vers l'agent communication.

## Captures à fournir

Liste précise et consignes dans `4-textes-exacts.md` : 19 images, dans `assets/captures/` de ce dépôt.

## Tests (deno test)

- Commandes : liste vide, commande invalide, agent chef injoignable (aucun brouillon), un seul brouillon par
  commande même relue plusieurs jours.
- Chaque sorte, dont un lieu introuvable (`failed`).
- Chiffres : acceptés s'ils viennent du séjour, refusés s'ils sont inventés.
- Stories : aucune sans commande.
- POST établissement : corps borné, aucun texte de message privé.

## Ordre

Les sujets choisis seul ne sont coupés qu'après un premier vrai brouillon tiré d'une commande ;
`stories.actif = false` arrive avec les stories sur commande.
