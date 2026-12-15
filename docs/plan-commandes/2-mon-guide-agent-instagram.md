# Plan — mon-guide-agent-instagram

**Proposé, rien n'est développé** avant ta validation. Détails : `4-textes-exacts.md` (C, G, H, J).

## Rôle visé

Il exécute les commandes de l'agent communication, lues chez l'agent chef (`GET /agent/instagram/idees`), sans
plus choisir de sujet ni de story. Le reste ne change pas.

## Préalable bloquant : configuration

Journal d'ig-plan du 15/12 : **`HUB_URL` et `HUB_TOKEN` sont vides tous les deux** (jamais publiés dans le
dépôt) ; l'agent chef n'est en plus joignable que par Tailscale.
- `config.schema.json` : déclarer `HUB_TOKEN` (secret, « fourni par l'agent chef, rien à saisir ») à côté de
  `HUB_URL`, et les secrets Tailscale.
- Carte « Configuration » > Agent Instagram : `HUB_URL` = `https://serveur-agents.<réseau>.ts.net:8443`, puis
  « Publier sur GitHub », qui publie aussi `HUB_TOKEN` (ajouté d'office par l'agent chef). La carte doit ensuite
  montrer les deux « présents sur GitHub ».
- `ig-plan.yml` et `ig-messages.yml` reliés à Tailscale (nœud éphémère `tag:agent-instagram`, port 8443 seul).
  `.github/` est interdit à agent-dev : c'est toi ou l'agent chef.
- L'un des deux manque : alerte ; avant la bascule, ig-plan garde ses propres sujets (aucune coupure).

## Changements

1. **Commandes** : `sujet.ts` n'est plus utilisé ; ig-plan lit les commandes (`lireCommandes`). Un brouillon par
   commande (`commande_id` unique). Commandes illisibles : aucun brouillon, une alerte, aucun repli.
2. **Selon le thème** : `sejour` (moteur sur la destination imposée) ; `lieu_meconnu`, `bar_cafe`,
   `table_marche`, `culture` (un lieu de cette catégorie tiré du séjour du moteur) ; `fonctionnalite`,
   `organisation`, `coulisses` (captures `assets/captures/<clé>.png`) ; `etablissement` (point 8). Lieu absent :
   `failed` avec sa raison.
3. **Texte** : accroche et appel à l'action de la commande repris mot pour mot ; le corps suit sa `structure` et
   s'adapte au séjour réel. Contrôles en code (`redaction.ts`), sur l'historique réellement publié : chiffres
   venus du séjour ou de la commande ; squelette conforme ; ni accroche, ni squelette, ni appel à l'action des
   10 derniers posts ; région absente des 5 derniers. Sinon une nouvelle rédaction, puis `failed`.
4. **7 gabarits** (annexe G), choisis par le `style_visuel` de la commande. Mêmes logo (`assets/brand/`),
   polices (Fraunces 600, Inter) et palette (`base.css`) ; rien dans les 120 px du bas.
   - `photo_pleine` : photo bord à bord, titre en bas sur dégradé.
   - `affiche` : très grand titre sur fond sable, médaillon photo.
   - `carte_postale` : photo paysage encadrée, légende courte dessous.
   - `mosaique` : 4 photos de lieux en grille, titre en pastille centrale.
   - `ecran` : capture dans un téléphone incliné, texte en colonne.
   - `parcours` : carte plein cadre, titre en cartouche.
   - `fiche` : texte seul sur fond encre, pictogramme de catégorie.

   `controles.mjs` refuse une couleur hors palette ou une autre police.
5. **Textes fixes supprimés** (annexe H) :
   - « N jours à X » : exemple d'angle de `sujet.ts`, sous-titre « destination · N jours » de la couverture,
     angle « Un séjour à X » des stories ;
   - « Carnet de voyage » : surtitre de `couverture.html` et des stories coulisses (`diapos.mjs`) ;
   - « Lien dans la bio » imposé : constante `APPEL` et contrôle de `redaction.ts`, `fin.html` ;
   - diapositive de fin identique (`fin.html`) : remplacée par une fin variable ou rien.

   `verifier-principes.mjs` refuse ces textes en dur, et tout appel vers l'agent communication.
6. **Stories** : `stories.actif = false` ; une story seulement par commande `format = story`.
7. **Diversité** : `regles.diversite` et `ig-calendar-sync` ne font plus que contrôler.
8. **Établissement** (`ig-messages`) : séjour et brouillon préparés comme aujourd'hui, puis
   `POST /agent/instagram/etablissement` (nom, commune, identifiant du brouillon ; jamais le texte du message).
   La commande revient par la route des idées et se rattache au brouillon : pas de second brouillon.
9. **Lot de validation** : page « Validation » de l'administration, les 9 derniers posts publiés à côté des
   9 premières commandes rendues en entier (annexe J). « Valider le lot » coupe les sujets choisis seul ; chaque
   post garde son « Approuver ».
10. **Documentation** : README, PRINCIPES.md (annexe C).

## Tests (deno test, node --test)

- Commandes : vide, invalide, agent chef injoignable, `HUB_TOKEN` vide (alerte), un brouillon par commande.
- Chaque thème, dont un lieu introuvable ; chiffres inventés refusés ; reprise d'accroche, de squelette ou
  d'appel à l'action refusée ; région des 5 derniers refusée.
- Chaque gabarit rendu sans débordement, par format ; textes fixes absents.
- Lot : 18 posts affichés, rien de publiable sans « Approuver ».

## Ordre

Sujets choisis seul coupés après ta validation du lot (et non plus dès le premier brouillon tiré d'une
commande) ; `stories.actif = false` avec les stories sur commande.
