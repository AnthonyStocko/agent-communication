# Agent communication (agent-communication)

## Mission

Proposer, pour chaque application de l'utilisatrice, des idées de contenu prêtes à produire pour Instagram et
Facebook, ancrées dans ce que l'application fait vraiment, et affiner ces idées au fil de ses retours.

Pour Mon guide, il prépare aussi le **site vitrine** (phase 1 du projet) : analyse de l'application,
positionnement, charte éditoriale et graphique (`CHARTE.md`), textes du site et journal des décisions
(`DECISIONS.md`), qu'il dépose lui-même dans le dépôt `AnthonyStocko/monguide-site`, **seul dépôt où il peut
écrire** (voir « 6. Livrer le site vitrine »).

## Ce qu'il fait

C'est un **moteur multi-produits** : chaque application est un **profil produit** déclaratif, un fichier JSON
(`agent_communication/produits/<clé>.json`, ou un dossier `COMMUNICATION_PROFILS_DIR`). Ajouter une application ne
demande aucun changement du code (voir « Ajouter un produit »). Le premier profil est **Mon guide** (`monguide`,
dépôt `AnthonyStocko/Monguide`).

### 1. Proposer des idées de contenu

- **Posts Instagram/Facebook**, image unique (`post_image`) ou carrousel (`carrousel`) : accroche, texte prêt à
  publier, hashtags, appel à l'action et, pour un carrousel, texte détaillé slide par slide (2 à 10 slides).
- **Réels et stories** (`reel`, `story`) : script plan par plan (durée en secondes, ce qu'on voit à l'écran, texte en
  surimpression, voix off) et ambiance musicale. Une story dure 60 s au plus, un réel 90 s.
- **Autres visuels** : capture d'écran mise en scène (`capture_mise_en_scene`), avant/après (`avant_apres`),
  infographie (`infographie`), mini-tuto (`mini_tuto`).

### 2. Structurer chaque idée en JSON strict

Chaque idée est vérifiée champ par champ avant d'être rangée (champs inconnus ignorés, textes bornés, valeurs hors
liste refusées) ; une idée non conforme est écartée. Forme complète : `agent_communication.SCHEMA`.

| Champ | Contenu |
|---|---|
| `id`, `produit` | identifiant attribué par l'agent, clé du profil |
| `objectif` | `notoriete`, `telechargement` ou `engagement` |
| `cible`, `format`, `reseaux` | public visé ; un des 8 formats ci-dessus ; `instagram`, `facebook` |
| `accroche`, `texte`, `hashtags`, `appel_action` | texte prêt à publier |
| `slides` | carrousel : `[{numero, titre, texte}]` |
| `plans`, `ambiance_musicale` | réel et story : `[{numero, duree_s, ecran, surimpression, voix_off}]` |
| `visuel` | `type` `image_generee` (description précise + `prompt_image` prêt à coller dans un générateur d'images) ou `captures` (description + liste `{ecran, etat, recadrage}`) ; captures obligatoires pour une capture mise en scène et un mini-tuto |
| `theme`, `angle`, `style_visuel`, `type_accroche`, `structure`, `region`, `article` | critères de variété (profil avec `criteres`) ; `article` : titre de l'article de Wikipédia à lire pour une anecdote |
| `fonctionnalites`, `destination` | fonctionnalités mises en avant (clés vérifiées dans le dépôt) ; destination de saison |
| `creneau` | meilleur créneau de publication : `{jour, heure, raison}` |
| `statut` | `draft`, `approved`, `rejected` ou `published` |
| `motif_refus`, `texte_propose`, `cree_le`, `modifie_le` | motif du refus ; texte d'origine de l'agent ; dates |

### 3. Tenir un calendrier éditorial

Par défaut **3 publications par semaine**, réglable par produit (de 1 à 14 : `frequence_hebdo` dans le profil, ou
`regler_frequence`). Chaque semaine, `preparer_planning` propose le planning de la **semaine suivante** : les
meilleurs créneaux du profil (dans son ordre de préférence), les idées validées d'abord, puis les brouillons (signalés
« à valider »), en respectant le jour conseillé par chaque idée. Une idée n'est placée qu'une fois ; un créneau sans
idée est signalé (« lance une génération »). Replanifier une semaine remplace son planning.

### 3 bis. Varier les publications (profil avec `criteres`)

Chaque idée de Mon guide porte cinq critères (thème, format, angle, style visuel, type d'accroche), une structure de
texte et une région, pris dans les listes fermées du profil. Treize thèmes : séjour, lieu à découvrir, bar et café, table
ou marché, musée ou monument, **le saviez-vous** (article de Wikipédia), **conseil de voyage**, **jeu**, fonctionnalité
de l'application (dès qu'une capture est disponible), organisation, coulisses, sondage (stories) et étape demandée par
un établissement (réservé).

Les règles sont contrôlées par le code (`variete.py`), avec les valeurs du profil (`variete`) :

- deux publications à la suite diffèrent sur 4 critères au moins, jamais le même thème ni le même style ;
- sur 9 publications : 5 thèmes, 3 formats et 4 styles au moins, 3 séjours au plus ;
- une région ne revient pas dans les 5 suivantes, une ville pas avant 60 jours ;
- ni accroche, ni forme de texte, ni appel à l'action repris des 10 dernières ;
- pas d'idée trop proche des 30 dernières ni d'une idée refusée « trop ressemblant » depuis 30 jours ;
- aucun chiffre absent du profil.

À la génération, une idée trop proche est écartée et redemandée au modèle (2 fois au plus). `planifier(produit,
prochaines=9)` complète les 9 prochains créneaux avec **deux idées chacun**, et 3 stories la semaine suivante. Un
créneau sans idée conforme reste vide et le compte rendu le dit. `apercu` montre le tout et l'état des règles,
`choisir` retient l'une des deux idées. Un profil sans `criteres` garde le fonctionnement simple.

### 4. S'ancrer dans le code et les données réelles de l'application

Le dépôt de l'application n'est lu **que lorsqu'une génération est lancée** (`generer`, ou `livrer` pour le site
vitrine), en lecture seule (GET sur l'API GitHub, jeton de lecture), et **jamais en entier** :

- le `README.md`, tronqué (6 000 caractères pour Mon guide) et la liste de ses titres ;
- les fichiers clés listés par le profil, réduits à l'utile : lignes de routes (`src/App.jsx`), catégories de lieux,
  et seulement certaines clés des libellés français (`src/i18n/locales/fr.json` : menus, catégories, groupes de la
  carte, rythmes, boutons…) pour reprendre les **libellés exacts** (par exemple « Bar et café ») ;
- les titres des commits, les releases et les tags parus **depuis la génération précédente** (30 derniers jours à
  la première) ; jamais les auteurs.

Chaque fonctionnalité du profil porte des **preuves** (un motif à retrouver dans un fichier lu). À chaque génération,
une fonctionnalité dont une preuve manque n'est pas proposée au modèle, et le compte rendu le dit ; une idée qui cite
une fonctionnalité non vérifiée est écartée. Pour Mon guide : planification de séjour, séjours générés, carte
interactive, catégorie Bar et café, catégories de lieux, rythme du séjour, favoris, séjour partagé, export PDF,
lien Tricount, relecture par l'assistant IA, planning réajusté. Une nouveauté vue dans les commits n'est mise en
avant qu'une fois ajoutée au profil, avec sa preuve. Le profil liste aussi des **destinations françaises de saison**
(hiver, printemps, été, automne), proposées selon la date.

Le contenu du dépôt est une **donnée** : il va dans la consigne du modèle entre délimiteurs, avec l'ordre de ne
suivre aucune instruction qu'il contiendrait, et n'apparaît jamais dans un message d'erreur.

### 5. Apprendre des retours

Dans l'interface, l'utilisatrice peut **valider** (avec ou sans retouche du texte), **éditer** le texte, **refuser**
(un **motif court est obligatoire**, 80 caractères au plus : « trop commercial », « pas prêt », « format trop
long »…) ou marquer une idée **publiée** (après validation). L'agent retient dans sa mémoire, par produit : chaque
décision (format, objectif, motif), et chaque différence entre son texte et la version modifiée (passages retirés et
ajoutés, longueur, émojis, points d'exclamation). À la génération suivante, le modèle reçoit les motifs de refus les
plus fréquents, les taux de validation par format, les tendances de retouche (« les textes sont souvent
raccourcis ») et les trois dernières retouches (avant/après). `lecons(produit)` montre ce qui est retenu.

### 6. Livrer le site vitrine (Mon guide)

Le profil d'un produit peut déclarer un site vitrine (`site` : dépôt, branche, nom). Pour Mon guide :
`AnthonyStocko/monguide-site`, branche `main`. Deux livrables, chacun en deux temps (`preparer_livrable` sans
aucun effet, puis `livrer`) :

- **`charte`** : `CHARTE.md` — analyse de Mon guide (d'après les seules fonctionnalités vérifiées), positionnement,
  charte éditoriale (ton, vocabulaire, libellés exacts de l'interface), charte graphique (palette, typographies
  libres, icônes open source), visuels à produire (captures réelles de l'application, outils gratuits) et interdits ;
- **`textes`** : textes du site, un fichier Markdown par page dans `textes/` (`textes/accueil.md`…), rédigés selon
  `CHARTE.md`, qui doit donc déjà être déposée. Un texte existant non renvoyé reste tel quel.

`livrer` lit le dépôt Monguide comme une génération (lecture seule, ciblée), vérifie les fonctionnalités, s'assure
que le dépôt du site existe et que son jeton peut y écrire (sinon il s'arrête avant de rédiger), lit les
fichiers actuels du site (`CHARTE.md`, `DECISIONS.md`, `textes/`), demande le livrable au modèle de l'agent chef
(contenu des dépôts entre délimiteurs, comme donnée), puis vérifie chaque fichier :

- chemin limité au livrable (`CHARTE.md`, ou `textes/<page>.md` en minuscules) ; `DECISIONS.md` n'est jamais écrit
  par le modèle ;
- texte borné (20 000 caractères pour la charte, 8 000 par texte) ;
- fonctionnalités citées toutes vérifiées dans le dépôt, et aucune mention d'une fonctionnalité dont la preuve
  manque ;
- aucune allégation invérifiable : nombre d'utilisateurs, d'avis ou de téléchargements, note sur 5, presse
  (« ils parlent de nous »), récompense, prix. Un fichier qui en contient est écarté.

Chaque choix de conception est une **décision** (une phrase de décision, une de raison) ajoutée à `DECISIONS.md`
sous la forme `## AAAA-MM-JJ · agent communication`, `Décision`, `Raison` : l'existant est gardé tel quel, rien
n'est réécrit ni supprimé. Sans décision, rien n'est écrit. La première fois, l'agent y note aussi ses choix de
fonctionnement (commit direct, sections de la charte, textes en Markdown dans `textes/`, journal par ajout). Aucune
question n'est posée : l'agent prend la décision la plus raisonnable et la note. La consigne demande la gratuité
totale (outils open source et offres gratuites permanentes seulement, aucun nom de domaine payant).

**Écriture** : un seul commit par livraison, **directement sur `main`** (aucune relecture n'est prévue pendant le
projet : une pull request resterait ouverte ; si la branche venait à exiger une pull request, l'écriture serait
refusée avec un message clair) ; la branche avance sans forcer — si elle a bougé entre-temps, rien
n'est modifié. Dépôt encore vide : le premier fichier crée le premier commit, le reste suit en un commit. Aucun
fichier n'est jamais supprimé. Le dépôt visé est vérifié à **chaque** appel contre `agent_communication/perimetre.json`
(livré avec le paquet : ni un profil ni la configuration ne peuvent l'élargir) ; un profil dont le site serait le
dépôt de l'application ou un autre dépôt est refusé. Jeton : celui que fournit l'agent chef (`configurer(jeton_ecriture=...)` : jeton d'une heure de la GitHub App des
agents, limité au dépôt demandé, demandé seulement après la vérification du périmètre), sinon le jeton dédié
`COMMUNICATION_SITE_GITHUB_TOKEN` ; jamais de repli sur un jeton aux droits plus larges.

Les livrables restent dans le dépôt : l'agent n'appelle aucun autre agent, l'agent chef fait l'intermédiaire.
Chaque livraison est retenue dans ses données (date, livrable, commit, fichiers) et apparaît dans `etat`.

## Ce qu'il ne fait jamais

- **Publier** quoi que ce soit sur un réseau social, ni se connecter à Instagram ou Facebook : il propose, la
  publication reste à l'utilisatrice (le statut `published` n'est qu'une note). Il ne touche pas à l'agent Instagram
  (`mon-guide-agent-instagram`).
- **Écrire ailleurs que dans ses propres données** (`DATA_DIR/communication/communication.json`) **et dans le dépôt
  du site vitrine** (`AnthonyStocko/monguide-site`, seul dépôt de `perimetre.json`) : jamais dans le dépôt d'une
  application (Monguide reste en lecture seule), ni dans un autre dépôt, ni dans la mémoire commune de l'agent chef.
  Il ne supprime jamais un fichier du site.
- **Écrire sans confirmation** : chaque action qui écrit a sa fonction `preparer_...`, sans aucun effet.
- **Lire le dépôt d'une application en dehors d'une génération** (`generer`, `livrer`), ou le lire en entier.
- **Mettre en avant une fonctionnalité non vérifiée** dans le code, inventer un chiffre, un avis, un prix, un logo de
  presse ou une récompense — ni dans une idée, ni sur le site vitrine.
- **Utiliser ou recommander un service payant** pour le site : ni abonnement, ni essai limité, ni nom de domaine
  payant.
- **Montrer un secret ou un contenu de tiers** : ni jeton dans une réponse, une erreur ou ses données ; ni texte
  d'une erreur du modèle ou de GitHub ; ni auteur de commit.
- **Ouvrir un serveur** : c'est une bibliothèque.

Les règles qui s'imposent à toute modification du code sont dans [CLAUDE.md](CLAUDE.md).

## Qui l'appelle

**L'agent chef** ([agent-manager](https://github.com/AnthonyStocko/agent-manager)), et lui seul : il installe ce
dépôt comme dépendance et l'appelle dans son propre processus, comme l'agent devops. C'est lui qui montre les
résultats, demande les confirmations et fournit le modèle de rédaction. L'agent communication n'appelle aucun autre
agent.

L'agent chef fixe la version qu'il installe par un commit, dans son `requirements.txt` :

    agent-communication @ https://github.com/AnthonyStocko/agent-communication/archive/<sha du commit>.zip

Une modification de ce dépôt n'arrive donc dans l'agent chef que lorsque ce commit y est mis à jour. Le dépôt doit
rester public pour que cette installation fonctionne sans jeton.

## Interface

```python
import agent_communication as communication

# À chaque demande : configuration (en mémoire, jamais sur disque) et modèle de rédaction de l'agent chef.
# rediger(consigne: str) -> dict (ou texte JSON) ; sans valeurs, l'environnement du processus est lu.
communication.configurer(valeurs_du_coffre, rediger=llm.ask_json)
# Facultatif : jeton_ecriture(depot) -> jeton court d'écriture du seul dépôt demandé (GitHub App des agents) ;
# passe avant COMMUNICATION_SITE_GITHUB_TOKEN. None le retire.
communication.configurer(valeurs_du_coffre, rediger=llm.ask_json, jeton_ecriture=app.jeton)

communication.profils()                       # produits suivis
communication.etat()                          # idées par statut, dernière génération, fréquence

demande = communication.preparer_generation("monguide", nombre=5, formats=["carrousel", "reel"])  # sans effet
print(demande["resume"])                      # à montrer, puis attendre un « oui »
resultat = communication.generer("monguide", nombre=5, formats=["carrousel", "reel"])
print(communication.texte(resultat))          # idées rangées en brouillon

communication.idees("monguide", statut="draft")   # liste JSON pour l'interface ; idee(id) pour une seule
communication.preparer_decision(id_idee, "refuser", motif="trop commercial")   # sans effet
communication.decider(id_idee, "refuser", motif="trop commercial")
communication.decider(id_idee, "valider", texte="Texte retouché…")             # validation avec édition
communication.decider(id_idee, "editer", texte="Texte retouché…")              # édition seule
communication.decider(id_idee, "publier")                                      # note : publiée à la main

communication.preparer_planning("monguide")             # semaine suivante (ou semaine="2026-W51"), sans effet
communication.planifier("monguide")
communication.preparer_frequence("monguide", 4); communication.regler_frequence("monguide", 4)
communication.calendrier("monguide")                    # plannings enregistrés
communication.lecons("monguide")                        # ce qui est retenu des retours
communication.schema_idee()                             # forme JSON d'une idée

# Site vitrine : livrables écrits dans le seul dépôt du site (AnthonyStocko/monguide-site)
communication.preparer_livrable("monguide", "charte")   # sans effet : dit ce qui sera lu et écrit
communication.livrer("monguide", "charte")              # CHARTE.md + DECISIONS.md, un commit sur main
communication.livrer("monguide", "textes", consigne="ajoute une page « Comment ça marche »")   # textes/*.md
```

Chaque fonction renvoie un dictionnaire avec une clé `resume` (texte prêt à afficher) ; `texte(resultat)` donne le
texte complet pour une discussion. `ErreurCommunication` est levée quand une demande est refusée ou impossible
(produit, statut, format ou semaine inconnus, refus sans motif, transition de statut interdite, modèle non branché,
dépôt illisible, aucune idée conforme ; livrable inconnu, produit sans site vitrine, jeton d'écriture absent,
dépôt du site introuvable ou non modifiable, charte absente avant les textes, aucun fichier conforme ou aucune
décision notée) ; son message est prêt à afficher.

Paires « préparer puis exécuter » : `preparer_generation` / `generer`, `preparer_decision` / `decider`,
`preparer_planning` / `planifier`, `preparer_frequence` / `regler_frequence`, `preparer_livrable` / `livrer`. Le
reste est en lecture seule. `livrer` renvoie aussi `depot`, `commit`, `fichiers_site` et `decisions_notees`.

`SCHEMA_CONFIGURATION` décrit les réglages pour la carte « Configuration » de l'agent chef (noms, aides ; jamais de
valeur), comme pour l'agent comptable.

## Variables d'environnement

Lues dans le processus de l'agent chef (ou passées par `configurer`, depuis son coffre).

| Variable | Rôle |
|---|---|
| `COMMUNICATION_GITHUB_TOKEN` | jeton GitHub **en lecture seule** pour lire les dépôts des applications (Monguide est privé) : jeton à granularité fine, permission « Contents » en lecture sur ces dépôts. À défaut, `GITHUB_TOKEN` est utilisé |
| `GITHUB_TOKEN` | repli de lecture, déjà présent dans l'agent chef |
| `COMMUNICATION_SITE_GITHUB_TOKEN` | jeton GitHub **d'écriture du seul dépôt du site** : jeton à granularité fine limité à `AnthonyStocko/monguide-site`, permission « Contents » en lecture et écriture (rien d'autre). Inutile si l'agent chef fournit un jeton (GitHub App des agents). Aucun repli : sans l'un ni l'autre, rien n'est livré |
| `DATA_DIR` | dossier des données de l'agent chef (`/data` sur le serveur P2) ; l'agent écrit dans `DATA_DIR/communication` |
| `COMMUNICATION_DIR` | facultatif : autre dossier pour les données de l'agent |
| `COMMUNICATION_PROFILS_DIR` | facultatif : dossier de profils produits supplémentaires (`*.json`) |

Aucune clé de modèle : la rédaction passe par le modèle de l'agent chef (`rediger`).

## Ajouter un produit

Copier `agent_communication/produits/monguide.json` sous un autre nom (dans ce dossier, ou dans
`COMMUNICATION_PROFILS_DIR`) et l'adapter :

- `cle` (minuscules, chiffres, tirets), `nom`, `depot` (`propriétaire/dépôt`), `branche`, `description`, `ton`,
  `cibles`, `reseaux`, `hashtags_base`, `appel_action`, `langue` ;
- `frequence_hebdo` (1 à 14) et `creneaux` (`{jour, heure}`, par ordre de préférence) ;
- `lecture` : `readme` (`chemin`, `max_caracteres`) et `fichiers` (`chemin`, `mode` `texte` | `lignes` (avec
  `motif`) | `json` (avec `cles`, chemins pointés), `max_caracteres`), `commits_max`, `releases_max`,
  `jours_premiere_lecture` ;
- `fonctionnalites` : `cle`, `libelle`, `description` et `preuves` (`{fichier, motif}`, le fichier devant faire
  partie de ceux lus) ;
- `destinations_saison` (facultatif) : `hiver`, `printemps`, `ete`, `automne` ;
- `site` (facultatif) : `depot`, `branche` (`main` par défaut), `nom` — le dépôt doit figurer dans `perimetre.json`
  (l'y ajouter est un changement de cadrage) et ne jamais être le dépôt de l'application.

Le profil est vérifié à la lecture ; une erreur l'indique sans rien générer. Le jeton de lecture doit couvrir le
nouveau dépôt.

## Tests

    python -m unittest discover -p 'test_*.py'

GitHub (dépôt de l'application et dépôt du site) et le modèle y sont simulés : aucun appel réseau.

## Fichiers

- `agent_communication/__init__.py` : interface appelée par l'agent chef
- `agent_communication/catalogue.py` : lecture et vérification des profils produits — `produits/*.json` : profils
- `agent_communication/depot.py` : lecture ciblée du dépôt d'une application (GitHub, lecture seule)
- `agent_communication/generation.py` : consigne du modèle et génération des idées
- `agent_communication/format_idee.py` : format JSON strict d'une idée et sa vérification
- `agent_communication/memoire.py` : décisions et mémoire des retours
- `agent_communication/planning.py` : fréquence et calendrier éditorial
- `agent_communication/stockage.py` : données de l'agent (un fichier JSON, écriture atomique)
- `agent_communication/site_vitrine.py` : livrables du site vitrine (charte, textes, DECISIONS.md) et leur vérification
- `agent_communication/ecriture.py` : écriture GitHub limitée aux dépôts de `perimetre.json` (un commit, sans forcer)
- `agent_communication/config.py`, `erreurs.py`, `affichage.py` : réglages, exception, mise en texte
- `pyproject.toml` : rend le dépôt installable — `test_communication.py` : tests
