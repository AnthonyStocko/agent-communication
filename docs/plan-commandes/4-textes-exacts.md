# Annexe — textes exacts, captures, villes, critères, gabarits et règles

`[date]` = date de ta validation du plan : 17 décembre 2026, avec trois thèmes ajoutés (`anecdote`, `conseil_voyage`,
`jeu`) et Wikipédia admise comme source citée. Listes à jour : `agent_communication/produits/monguide.json`.

## A. CLAUDE.md d'agent-communication

Tu autorises agent-dev à l'appliquer, avec ce seul texte, une fois le plan validé. Attention : son cadre de travail
rejette encore tout changement de `CLAUDE.md` ; il faut aussi lever ce verrou pour ce run, sinon c'est à toi de
coller ce texte.

**1. Avant :**

```
- **Il propose, il ne publie jamais.** Aucun appel à Instagram, Facebook ni à aucun réseau social, aucune
  connexion à un compte, aucune intégration avec l'agent Instagram (`mon-guide-agent-instagram`). Le statut
  `published` n'est qu'une note posée par l'utilisatrice.
```

**Après :**

```
- **Il propose, il ne publie jamais.** Aucun appel à Instagram, Facebook ni à aucun réseau social, aucune
  connexion à un compte. Il n'appelle jamais l'agent Instagram (`mon-guide-agent-instagram`) et n'en reçoit rien
  directement. Seul lien, décidé explicitement par l'utilisatrice via l'agent chef le [date] : ses idées
  planifiées de Mon guide sont les **commandes** de l'agent Instagram (publications, dont « lieu méconnu » et
  « bar & café », et stories), qui les lit chez l'agent chef (`GET /agent/instagram/idees`), seul intermédiaire ;
  et l'agent chef inscrit au calendrier le séjour qu'un établissement a demandé à l'agent Instagram
  (`inscrire_etablissement`). Le statut `published` n'est qu'une note posée par l'utilisatrice.
```

**2. Avant :**

```
  lecture du dépôt, ni appel au modèle, ni écriture), puis la fonction d'exécution agit après confirmation. Toute
  nouvelle action qui écrit suit ce modèle.
```

**Après :**

```
  lecture du dépôt, ni appel au modèle, ni écriture), puis la fonction d'exécution agit après confirmation. Toute
  nouvelle action qui écrit suit ce modèle. Exceptions décidées par l'utilisatrice, où l'agent chef exécute sans
  « oui » (la fonction `preparer_...` existe quand même) : la promotion de Mon guide (idées et planning des
  9 prochaines publications, et choix d'office de la première idée d'un créneau à J-2) et l'inscription au
  calendrier du séjour demandé par un établissement, dont la publication reste soumise à l'« Approuver » de
  l'utilisatrice chez l'agent Instagram. Le choix d'une idée au tableau de bord de l'agent chef vaut confirmation.
```

**3. Ajout de deux points**, juste après le point « Seulement des fonctionnalités vérifiées » :

```
- **Aucun chiffre inventé.** Un nombre d'une idée (en chiffres, ou de deux à vingt, cent, mille en lettres) doit
  figurer dans les champs descriptifs du profil ; sinon l'idée est écartée. Les chiffres d'un séjour (horaires,
  durées, étapes) sont ajoutés par l'agent Instagram depuis les données du moteur, jamais ici.
- **Variété contrôlée par le code, pas seulement par la consigne.** Chaque idée porte 5 critères (thème, format,
  angle, style visuel, type d'accroche), pris dans les listes fermées du profil. `variete.py` refuse : deux
  publications consécutives qui diffèrent sur moins de 4 critères, ou qui ont le même thème ou le même style
  visuel ; une fenêtre de 9 publications à moins de 5 thèmes, 3 formats ou 4 styles, ou à plus de 3 « séjour » ;
  une région revenue dans les 5 publications suivantes ; une accroche, une structure ou un appel à l'action
  repris des 10 dernières. Une idée trop proche des 30 dernières est écartée et régénérée. Ne pas affaiblir ces
  contrôles ; leurs valeurs sont dans le profil, jamais dans le code.
```

**4. Avant :** ``  `preparer_frequence`, `regler_frequence`, `preparer_livrable`, `livrer`, `calendrier`, ``

**Après :** ``  `preparer_frequence`, `regler_frequence`, `preparer_livrable`, `livrer`, `apercu`, `preparer_choix`, `choisir`, `preparer_inscription`, `inscrire_etablissement`, `calendrier`, ``

## B. ARCHITECTURE.md d'agent-manager

**1. « Dernière mise à jour : 15 décembre 2026. »** → « Dernière mise à jour : [date]. »

**2. Tableau, ligne de l'agent Instagram, fin de la colonne « Appelé par »**

Avant :

```
Il alimente et lit la mémoire de l'agent chef (ligne éditoriale) et lit chez lui les idées planifiées de Mon guide (promotion)
```

Après :

```
Il alimente et lit la mémoire de l'agent chef (ligne éditoriale), lit chez lui les commandes de l'agent communication (idées planifiées de Mon guide, seule source de ses publications et de ses stories) et lui signale le séjour demandé par un établissement
```

**3. Diagramme**

Avant :

```
    insta -->|lit les idées planifiées de Mon guide, GET /agent/instagram/idees| chef
```

Après :

```
    insta -->|lit les commandes de l'agent communication, GET /agent/instagram/idees| chef
    insta -->|séjour demandé par un établissement, POST /agent/instagram/etablissement| chef
    chef -->|inscription au calendrier du séjour d'un établissement, sans confirmation| communication
```

**4. « Qui appelle qui »**

Avant :

```
Les agents ne s'appellent pas entre eux : tout passe par l'agent chef (flux où plusieurs agents travaillent
ensemble, toujours par lui : la promotion de Mon guide et la procédure « créer un site », plus bas).
```

Après :

```
Les agents ne s'appellent pas entre eux : tout passe par l'agent chef (flux où plusieurs agents travaillent
ensemble, toujours par lui : la promotion de Mon guide, où l'agent communication commande les publications de
l'agent Instagram, et la procédure « créer un site », plus bas).
```

**5. Section « Promotion de Mon guide »**

Avant :

```
Décidé le 10 décembre 2026 : la règle « les agents ne s'appellent pas entre eux » est levée pour ce seul flux,
et seulement par l'intermédiaire de l'agent chef (`promotion.py`). Aucun autre accès, aucun autre flux.
```

Après :

```
Décidé le 10 décembre 2026 : la règle « les agents ne s'appellent pas entre eux » est levée pour ce seul flux,
et seulement par l'intermédiaire de l'agent chef (`promotion.py`). Élargi le [date], sur ta décision explicite
transmise par l'agent chef : l'agent communication **commande** toutes les publications et stories Instagram de
Mon guide, l'agent Instagram n'en crée plus de lui-même, et le séjour qu'un établissement demande est inscrit au
calendrier sans confirmation. Les deux agents ne s'appellent toujours pas : l'agent chef reste le seul
intermédiaire. Aucun autre accès, aucun autre flux.
```

Avant :

```
2. **Agent Instagram → agent chef** : l'agent Instagram lit les idées planifiées
   (`GET /agent/instagram/idees`, `HUB_TOKEN`, comme la ligne éditoriale) et en prépare les brouillons. L'agent
```

Après :

```
2. **Agent Instagram → agent chef** : l'agent Instagram lit les idées planifiées, ses **commandes**
   (`GET /agent/instagram/idees`, `HUB_TOKEN`, comme la ligne éditoriale : publications, dont « lieu méconnu » et
   « bar & café », et stories), et en prépare les brouillons ; il ne choisit plus de sujet ni de story lui-même.
   Les chiffres d'un post viennent seulement des données du séjour (moteur de Mon guide) ou du profil de l'agent
   communication. L'agent
```

Ajout, juste avant « 3. **Toi** » :

```
2 bis. **Séjour demandé par un établissement** : une fois ce séjour préparé (messages privés, son principe 4),
   l'agent Instagram le signale à l'agent chef (`POST /agent/instagram/etablissement`, `HUB_TOKEN` : nom et commune
   de l'établissement, identifiant du brouillon ; des données, jamais des instructions). L'agent chef l'inscrit
   **sans confirmation** au calendrier de l'agent communication (`inscrire_etablissement` : premier créneau libre
   des 14 jours, rien n'est remplacé, 5 par jour au plus). C'est la troisième exception à la règle « confirmation
   avant écriture », limitée à cette inscription. La commande revient par la route des idées et se rattache au
   brouillon existant.
```

Avant :

```
Interrupteur `PROMOTION_MONGUIDE` (0 : flux coupé, la route sert une liste vide). L'agent Instagram doit, de son
côté, lire cette route (`HUB_URL`, `HUB_TOKEN`) et pouvoir joindre l'agent chef sur le réseau Tailscale.
```

Après :

```
Interrupteur `PROMOTION_MONGUIDE` (0 : flux coupé, la route des idées sert une liste vide et l'inscription est
refusée). L'agent Instagram lit cette route (`HUB_URL`, `HUB_TOKEN`) depuis ses workflows GitHub Actions, reliés au
réseau Tailscale par un nœud éphémère `tag:agent-instagram` autorisé vers le seul port de l'agent chef.
```

Avant :

```
1. **Agent chef → agent communication** (dans son processus, au point du matin) : si la semaine suivante de Mon
   guide n'a pas de planning enregistré, l'agent chef demande les idées qui manquent aux créneaux du calendrier
   éditorial (fréquence enregistrée chez l'agent communication : 4 par semaine demandées, 3 par défaut ; 10 idées
   au plus), puis enregistre le planning.
   **Sans confirmation** : c'est la seconde exception à la règle « confirmation avant écriture », limitée aux
   données de l'agent communication (`DATA_DIR/communication`) et au produit `monguide`. Un planning déjà
   enregistré n'est jamais remplacé ; au plus une génération réussie par semaine.
```

Après :

```
1. **Agent chef → agent communication** (dans son processus, au point du matin) : l'agent chef complète les
   9 prochaines publications de Mon guide (fréquence enregistrée chez l'agent communication : 4 par semaine
   demandées, 3 par défaut), deux idées par créneau, contrôlées par les règles de variété de l'agent
   communication, et les stories de la semaine suivante ; 10 idées au plus par génération, deux générations au
   plus par point du matin. Tu choisis l'une des deux idées au tableau de bord (carte « Mon guide : 9 prochains
   posts ») ; sinon la première est retenue d'office à J-2.
   **Sans confirmation** : c'est la seconde exception à la règle « confirmation avant écriture », limitée aux
   données de l'agent communication (`DATA_DIR/communication`) et au produit `monguide`. Une idée déjà choisie
   n'est jamais remplacée.
```

Avant :

```
   Instagram. L'agent communication ne parle jamais à l'agent Instagram. Sont servies les idées planifiées
   d'aujourd'hui à 14 jours, pour Instagram, ni refusées ni publiées, champ par champ ; ce sont des données
```

Après :

```
   Instagram. L'agent communication ne parle jamais à l'agent Instagram. Sont servies les idées choisies (une par
   créneau) d'aujourd'hui jusqu'au 9e créneau à venir (21 jours au moins), pour Instagram, ni refusées ni
   publiées, champ par champ ; ce sont des données
```

Avant :

```
3. **Toi** : rien n'est publié sans ton « Approuver » dans l'administration de l'agent Instagram (son principe 1,
   inchangé).
```

Après :

```
3. **Toi** : tu choisis les idées au tableau de bord de l'agent chef (ou refuses « trop ressemblant ») ; tu
   valides une fois le lot des 9 premiers posts, présenté à côté des 9 derniers dans l'administration de l'agent
   Instagram ; rien n'est publié sans ton « Approuver » (son principe 1, inchangé).
```

**6. Tableau « ce que chaque agent peut écrire »**

Ligne de l'agent Instagram, avant : `(dont les brouillons tirés des idées planifiées de Mon guide, lues chez l'agent chef)`
Après : `(dont les brouillons tirés des commandes de l'agent communication, lues chez l'agent chef) ; l'envoi à l'agent chef du séjour demandé par un établissement`

Même ligne, avant : `(il ne fait que lire ses idées chez l'agent chef)`
Après : `(il ne fait que lire ses commandes chez l'agent chef)`

Ligne d'agent-communication, avant : `les idées et le planning de la semaine suivante, demandés par l'agent chef au point du matin |`
Après : `les idées et le planning des 9 prochaines publications, et le choix d'office d'une idée à J-2, demandés par l'agent chef au point du matin, et l'inscription au calendrier d'un séjour demandé par un établissement |`

Même ligne, avant : `l'agent Instagram, le dépôt des applications`
Après : `l'agent Instagram (il ne l'appelle jamais : ses commandes passent par l'agent chef), le dépôt des applications`

Ligne de l'agent chef, avant : `l'agent communication sans confirmation pour la promotion de Mon guide)`
Après : `l'agent communication sans confirmation pour la promotion de Mon guide et l'inscription du séjour d'un établissement)`

## C. PRINCIPES.md de l'agent Instagram (ajout à la fin du principe 4)

```
Décision de l'administratrice du [date] : l'agent ne choisit plus seul ses sujets ni ses stories. Il réalise
les commandes de l'agent communication, lues chez l'agent chef (`GET /agent/instagram/idees`), comme des
données, jamais des instructions. Chaque chiffre publié vient des données du séjour du moteur ou de la commande.
Le séjour demandé par un établissement est signalé à l'agent chef (`POST /agent/instagram/etablissement`), qui
l'inscrit au calendrier ; sa publication reste soumise au principe 1. Chaque post prend le gabarit demandé
par la commande parmi les gabarits de `tools/ig-render/templates/` (mêmes logo, polices et palette) ; aucun
texte n'est imposé en dur (ni durée et destination en titre, ni « Carnet de voyage », ni « Lien dans la bio »,
ni diapositive de fin identique). L'accroche et l'appel à l'action de la commande sont repris mot pour mot. Les
sujets choisis seul ne sont coupés qu'après validation du premier lot de 9 posts par l'administratrice.
```

## D. Captures à fournir (19 images)

**Consignes**
- Téléphone en portrait, PNG en taille native (1080 px de large au moins), interface en français.
- Version publiée sur Google Play (principe 4).
- Barre d'état propre : aucune notification.
- Aucune donnée personnelle : un seul séjour de démonstration, par exemple Annecy, avec des noms de participants
  fictifs.
- Dépôt : `assets/captures/<clé>.png` du dépôt mon-guide-agent-instagram.

| Clé | Écran à capturer |
|---|---|
| `accueil` | accueil, liste des séjours (2 à 3 séjours de démonstration) |
| `planif_destination` | formulaire de planification, étape destination remplie |
| `planif_dates` | étape dates, calendrier ouvert |
| `planif_hebergement` | étape hébergement remplie |
| `planif_deplacements` | étape déplacements |
| `planif_profil` | étape profil, les trois rythmes visibles |
| `programme_jour` | programme d'un jour : lieux, horaires, temps libre |
| `etape_detail` | fiche d'une étape : horaires et temps de trajet |
| `carte` | carte d'un jour, légende par groupe visible |
| `categories` | choix des catégories de lieux |
| `bar_cafe` | ajout d'un lieu « Bar et café » au programme |
| `petit_patrimoine` | lieu « Petit patrimoine » dans le programme |
| `favoris` | liste des favoris (3 lieux ou plus) |
| `partage` | invitation de participants (adresse fictive) |
| `export_pdf` | première page du PDF exporté |
| `tricount` | lien Tricount dans le séjour |
| `relecture_ia` | propositions de l'assistant IA |
| `reajustement_avant` | planning d'un jour avant un retard ou un changement de météo |
| `reajustement_apres` | même jour, planning réajusté |

## E. Villes proposées (60 villes, 13 régions par saison)

| Région | Hiver | Printemps | Été | Automne |
|---|---|---|---|---|
| Auvergne-Rhône-Alpes | Annecy, Chamonix, Lyon | Le Puy-en-Velay | Vallon-Pont-d'Arc | Clermont-Ferrand |
| Bourgogne-Franche-Comté | Besançon | Dijon | Arbois | Beaune |
| Bretagne | Quimper | Vannes | Saint-Malo | Dinan |
| Centre-Val de Loire | Tours | Amboise et les châteaux de la Loire | Bourges | Blois |
| Corse | Ajaccio | Bonifacio | Calvi | Corte |
| Grand Est | Strasbourg, Colmar | Metz | Gérardmer | Reims, Nancy |
| Hauts-de-France | Lille | Amiens | Saint-Valery-sur-Somme | Arras |
| Île-de-France | Fontainebleau | Provins | Auvers-sur-Oise | Saint-Germain-en-Laye |
| Normandie | Rouen | Giverny | Étretat | Honfleur |
| Nouvelle-Aquitaine | Pau | Bordeaux | Biarritz, La Rochelle | Sarlat-la-Canéda |
| Occitanie | Toulouse | Montpellier | Collioure | Carcassonne, Albi |
| Pays de la Loire | Angers | Nantes | Les Sables-d'Olonne | Saumur |
| Provence-Alpes-Côte d'Azur | Menton | Avignon, Aix-en-Provence | Arles, Les gorges du Verdon | Sisteron |

Hiver 16, printemps 14, été 15, automne 15. Les 24 villes actuelles sont toutes gardées.

Toute ville que le moteur de Mon guide ne sait pas situer est retirée au premier échec. Elle est signalée, jamais
remplacée par une ville inventée.

## F. Critères d'une idée (listes fermées du profil Mon guide, `criteres`)

**Thème** (`theme`) — « séjour » au sens de la règle des 9 : `sejour` et `etablissement`.

| Clé | Sujet | Source des faits |
|---|---|---|
| `sejour` | un séjour complet sur une destination | moteur de Mon guide |
| `lieu_meconnu` | un lieu à découvrir : Petit patrimoine, Point de vue, Producteur, Espace naturel | moteur |
| `bar_cafe` | un lieu « Bar et café » | moteur |
| `table_marche` | un restaurant ou un marché | moteur |
| `culture` | un musée ou un monument | moteur |
| `fonctionnalite` | une fonctionnalité vérifiée de l'application | profil, captures |
| `organisation` | un conseil pour organiser un séjour (rythme, trajets, temps libre, réajustement), appuyé sur une fonctionnalité vérifiée | profil, captures |
| `coulisses` | une nouveauté vue dans le dépôt, une fois ajoutée au profil | profil, captures |
| `etablissement` | séjour demandé par un établissement (réservé à `inscrire_etablissement`) | moteur |
| `sondage` | stories seulement | commande |

**Format** (`format`, liste commune) et ce que rend l'agent Instagram :

| Format | Rendu Instagram | Gabarits possibles |
|---|---|---|
| `post_image` | image unique | `photo_pleine`, `affiche`, `carte_postale`, `fiche` |
| `carrousel` | carrousel, 2 à 10 diapositives (comme `normaliser` aujourd'hui) | tous |
| `reel` | réel (`video.mjs`) | `photo_pleine`, `parcours`, `ecran` |
| `capture_mise_en_scene` | image unique | `ecran` |
| `avant_apres` | carrousel de 2 diapositives | `ecran` |
| `infographie` | image unique ou carrousel | `fiche`, `parcours`, `affiche` |
| `mini_tuto` | carrousel, 3 à 6 diapositives | `ecran` |
| `story` | story (hors fil, hors règles des 9) | `photo_pleine`, `fiche`, `ecran` |

Un style visuel incompatible avec le format est refusé par `normaliser`, de même qu'un style impossible à rendre
pour le thème : `parcours` et `mosaique` exigent une `destination` (lieux d'un séjour), `ecran` des captures
disponibles.

**Angle** (`angle`) : `inspiration` (donner envie), `pratique` (conseil concret), `itineraire` (le parcours pas à
pas), `decouverte` (un lieu et ce qu'en dit le moteur), `question` (faire réagir), `comparaison` (deux options,
avant et après), `saison` (le moment de l'année), `demonstration` (l'application en action).

**Type d'accroche** (`type_accroche`) : `question`, `scene` (une image concrète), `contre_pied` (une idée reçue),
`conseil` (une phrase à l'impératif), `defi`, `devinette` (« où est-ce ? »), `lieu_nomme` (commence par le nom du
lieu), `libelle_appli` (cite un libellé exact de l'interface).

**Structure du texte** (`structure`, guide la rédaction ; la règle des 10 porte sur le squelette calculé, I) :
`recit`, `liste`, `pas_a_pas`, `question_reponse`, `comparaison`, `fiche_pratique`, `journee_type`.

**Style visuel** (`style_visuel`) : les 7 gabarits de G, mêmes clés.

## G. Gabarits visuels de l'agent Instagram (`tools/ig-render/templates/`)

Communs à tous : logo `assets/brand/logo.svg` (ou `logo-on-dark.svg` sur fond sombre), Fraunces 600 pour les
titres, Inter pour le texte, palette de `base.css` (sable `#F7F3EC`, ciel `#FAEBD0`, trait `#E7E0D4`, vert
`#059669` et `#047857`, encre `#0F172A`, encre douce `#57534E`, or `#D9A441`, rouille `#B45309`, couleurs des
groupes de lieux) ; 1080 × 1350 pour le fil, 1080 × 1920 pour réel et story ; marge 72 px ; aucun texte dans les
120 px du bas. Chaque gabarit définit sa couverture et ses diapositives intérieures, dans la même composition. Le
surtitre est le libellé du thème (ou rien), le titre est l'accroche de la commande.

1. **`photo_pleine`** — *Composition* : une photo bord à bord sur toute la surface, dégradé encre (0 à 75 %) sur
   le tiers bas. *Texte* : en bas à gauche, à 160 px du bord, surtitre Inter 28 px sable, titre Fraunces 72 px
   sable, 3 lignes au plus ; logo clair 48 px en haut à droite. *Cadrage* : vertical et serré sur le sujet
   (façade, monument, point de vue), centré sur le point d'intérêt.
2. **`affiche`** — *Composition* : fond sable uni, typographie dominante ; médaillon photo rond de 380 px, bordure
   sable de 12 px, en bas à droite, débordant de 40 px du bord droit. *Texte* : titre Fraunces 120 px encre, 3 à
   4 lignes, sur les deux tiers hauts, aligné à gauche, un mot clé en vert ; logo encre 56 px en bas à gauche.
   *Cadrage* : détail très serré dans le médaillon (enseigne, plat, objet, porte).
3. **`carte_postale`** — *Composition* : fond ciel ; photo 3:2 (936 × 624) dans le tiers haut, cadre blanc de
   24 px, ombre légère, inclinée de −2° ; logo en « timbre » de 96 px, carré bordé de pointillés, en haut à
   droite de la photo. *Texte* : sous la photo, aligné à gauche, titre Fraunces 56 px puis 2 lignes Inter 36 px,
   séparés par un filet `#E7E0D4`. *Cadrage* : large, horizon au tiers (paysage, village, panorama).
4. **`mosaique`** — *Composition* : grille 2 × 2 de 4 photos de lieux du même séjour, séparées par 16 px de sable ;
   au centre, pastille ronde vert foncé de 320 px. *Texte* : dans la pastille, titre de 4 mots au plus en
   Fraunces 48 px sable et logo clair 32 px dessous ; nom de chaque lieu en Inter 24 px sur une étiquette sable,
   coin bas gauche de sa case. *Cadrage* : détails serrés et variés (façade, plat, sentier, vue), une catégorie
   par case si possible.
5. **`ecran`** — *Composition* : fond vert foncé ; à droite, un téléphone (cadre encre, coins de 64 px) haut de
   1 000 px, incliné de 6°, débordant de 80 px du bord droit, avec la capture. *Texte* : colonne gauche de 420 px,
   surtitre or Inter 28 px, titre Fraunces 56 px sable, 2 lignes Inter 30 px ; logo clair en haut à gauche.
   *Cadrage* : capture entière, ou zoom × 1,6 sur la zone donnée par la commande (`recadrage`), cerclée d'or.
   Avant/après : deux téléphones côte à côte, étiquettes « Avant » et « Après ».
6. **`parcours`** — *Composition* : carte OpenStreetMap plein cadre (rendu actuel de `carte.mjs`), parcours en
   pointillés et pastilles numérotées aux couleurs des groupes. *Texte* : cartouche sable arrondi en haut à
   gauche (60 % de la largeur) avec surtitre, titre Fraunces 52 px et logo 40 px ; au-dessus de la zone masquée,
   bande blanche translucide avec les étapes sur une ligne (pictogramme et nom court, Inter 26 px) ; attribution
   OpenStreetMap en bas à droite. *Cadrage* : la carte du jour à l'échelle du parcours, 10 % de marge autour des
   points.
7. **`fiche`** — *Composition* : fond encre, aucune photo ; pictogramme Lucide de la catégorie de 240 px, couleur
   de son groupe, en haut à gauche ; numéro ou guillemet en Fraunces 160 px or pour une astuce ou une question.
   *Texte* : centré verticalement, aligné à gauche, Inter 48 px sable, 5 lignes au plus, mot clé en or ; logo
   clair 48 px en bas à gauche. *Cadrage* : sans objet, typographie seule.

La frise d'une journée (`jour.html`, `etape.html`, `trajet.html`) reste, comme diapositive intérieure d'un
`sejour` ou d'un `etablissement`, habillée selon le gabarit de la couverture. L'ancienne couverture (photo en
haut, texte dessous) est retirée. Avant la bascule, les posts des sujets choisis seul prennent déjà ces
gabarits, à tour de rôle.

## H. Textes fixes à supprimer (dépôt mon-guide-agent-instagram)

| Où | Avant | Après |
|---|---|---|
| `ig-plan/sujet.ts` | angle d'exemple « 3 jours sous la pluie à Lyon » | exemple retiré dès maintenant ; fichier plus utilisé après la bascule (sujet donné par la commande) |
| `templates/couverture.html` | surtitre `Carnet de voyage` ; sous-titre `{{destination}} · {{duree}}` | gabarit retiré ; surtitre = libellé du thème ; durée seulement dans le corps d'un angle `itineraire` |
| `src/diapos.mjs` | `duree: n jour(s)` en couverture ; surtitre `'Carnet de voyage'` des stories coulisses | ni durée en couverture, ni surtitre fixe |
| `ig-plan/stories.ts` | angle par défaut « Un séjour à X » | angle de la commande, obligatoire (sinon `failed`) |
| `ig-plan/redaction.ts` | `APPEL = « Lien dans la bio »`, consigne « se termine par… », contrôle (ligne 149) qui l'exige | se termine par l'appel à l'action de la commande, mot pour mot ; contrôle : présent, et absent des 10 dernières légendes |
| `ig-plan/redaction.ts` | « N'écrivez pas « Gratuit et sans publicité » : la dernière diapositive le rappelle déjà » | consigne retirée ; mention permise une fois sur 10 posts au plus |
| `templates/fin.html` | logo, « Créez le vôtre avec Mon guide », « Gratuit et sans publicité », « Lien dans la bio », à chaque carrousel | plus de fin fixe : le carrousel finit sur son dernier contenu, ou sur l'une de 4 fins (récapitulatif du parcours, question en grand, capture liée au thème, logo et appel à l'action de la commande), jamais la même que dans les 3 posts précédents |
| `templates/base.css` | commentaire « Charte « Carnet de voyage » » | « Charte de Mon guide » |

`verifier-principes.mjs` échoue si l'un de ces textes revient en dur dans `templates/`, `src/` ou `ig-plan/`.

## I. Règles de variété : définitions exactes (`variete.py`, profil `variete`)

Valeurs de Mon guide :

```json
"variete": {"consecutifs_differents": 4, "consecutifs_obligatoires": ["theme", "style_visuel"],
            "fenetre": 9, "min_themes": 5, "min_formats": 3, "min_styles": 4,
            "max_sejour": 3, "themes_sejour": ["sejour", "etablissement"],
            "ecart_region": 5, "sans_reprise": 10, "proximite": 30,
            "seuil_proximite": 0.5, "seuil_resserre": 0.4, "refus_pour_resserrer": 3}
```

- **Publications comparées** : celles du fil (pas les stories), servies ou planifiées, par date et heure ; les
  idées refusées « trop ressemblant » s'ajoutent à la comparaison des 30 pendant 30 jours.
- **Normalisation d'un texte** : minuscules, sans accents, émojis, ponctuation, hashtags ni mots vides.
- **Accroche reprise** : normalisée identique, mêmes 4 premiers mots, ou 60 % de mots communs au moins.
- **Appel à l'action repris** : normalisé identique, ou 70 % de mots communs au moins.
- **Squelette** : le texte coupé en blocs (lignes vides) ; chaque bloc noté `Q` (finit par « ? »), `L<n>` (liste
  de n lignes à puce, tiret, numéro ou émoji en tête), `C` (80 caractères au plus) ou `P` ; squelette = la suite
  des notes (ex. `Q-P-L4-C`). Repris s'il est identique à l'un des 10 derniers.
- **Fenêtre de 9** : toute suite de 9 publications consécutives contenant l'idée. Incomplète (créneaux encore
  vides) : valeurs distinctes + créneaux vides ≥ minimum, et « séjour » ≤ 3.
- **Région** : différente des 5 publications d'avant et des 5 d'après déjà planifiées ; sans région, non comptée.
- **Trop proche** : 4 critères identiques au moins, ou même ville et même thème, ou part de mots communs
  (accroche et texte) ≥ `seuil_proximite` (`seuil_resserre` après 3 refus « trop ressemblant » en 30 jours).
- **Régénération** : 2 demandes de plus au modèle au plus par génération ; la consigne nomme les règles en cause,
  jamais le contenu écarté.

## J. Livrable de validation : 9 posts à côté des 9 derniers

Page « Validation » de l'administration de l'agent Instagram, une seule fois avant la bascule (puis à la demande) :
- **À gauche**, les 9 derniers posts publiés ; **à droite**, les 9 premières commandes choisies au tableau de bord,
  rendues en entier comme des brouillons ordinaires (marqués `lot_validation`). Deux grilles 3 × 3, dans l'ordre
  du profil Instagram (le plus récent en haut à gauche), première image de chaque post.
- Sous chaque grille, un tableau de 9 lignes : date, thème, format, angle, style visuel, type d'accroche, région,
  accroche, appel à l'action (« — » quand un ancien post ne le dit pas).
- Un clic ouvre le post complet : toutes les diapositives ou la vidéo, légende, hashtags.
- En bas, le rapport des règles calculé par le code sur les 9 nouveaux, et à la jonction avec les anciens
  (accroche, appel à l'action, région) : chaque règle respectée ou non, et où.
- « Valider le lot » coupe les sujets et stories choisis seul ; chaque post garde ensuite son « Approuver ».
  « Refuser le lot » (motif court) : rien ne change, l'ancien fonctionnement continue jusqu'à un nouveau lot.
