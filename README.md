# Agent communication (agent-communication)

## Mission

Proposer, pour chaque application de l'utilisatrice, des idées de contenu prêtes à produire pour Instagram et
Facebook, ancrées dans ce que l'application fait vraiment, et affiner ces idées au fil de ses retours.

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

### 4. S'ancrer dans le code et les données réelles de l'application

Le dépôt de l'application n'est lu **que lorsqu'une génération est lancée** (`generer`), en lecture seule (GET sur
l'API GitHub), et **jamais en entier** :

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

## Ce qu'il ne fait jamais

- **Publier** quoi que ce soit sur un réseau social, ni se connecter à Instagram ou Facebook : il propose, la
  publication reste à l'utilisatrice (le statut `published` n'est qu'une note). Il ne touche pas à l'agent Instagram
  (`mon-guide-agent-instagram`).
- **Écrire ailleurs que dans ses propres données** (`DATA_DIR/communication/communication.json`) : ni dans le dépôt
  d'une application (lecture seule), ni dans la mémoire commune de l'agent chef, ni sur GitHub.
- **Écrire sans confirmation** : chaque action qui écrit a sa fonction `preparer_...`, sans aucun effet.
- **Lire le dépôt en dehors d'une génération**, ou le lire en entier.
- **Mettre en avant une fonctionnalité non vérifiée** dans le code, inventer un chiffre, un avis ou un prix.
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
```

Chaque fonction renvoie un dictionnaire avec une clé `resume` (texte prêt à afficher) ; `texte(resultat)` donne le
texte complet pour une discussion. `ErreurCommunication` est levée quand une demande est refusée ou impossible
(produit, statut, format ou semaine inconnus, refus sans motif, transition de statut interdite, modèle non branché,
dépôt illisible, aucune idée conforme) ; son message est prêt à afficher.

Paires « préparer puis exécuter » : `preparer_generation` / `generer`, `preparer_decision` / `decider`,
`preparer_planning` / `planifier`, `preparer_frequence` / `regler_frequence`. Le reste est en lecture seule.

`SCHEMA_CONFIGURATION` décrit les réglages pour la carte « Configuration » de l'agent chef (noms, aides ; jamais de
valeur), comme pour l'agent comptable.

## Variables d'environnement

Lues dans le processus de l'agent chef (ou passées par `configurer`, depuis son coffre).

| Variable | Rôle |
|---|---|
| `COMMUNICATION_GITHUB_TOKEN` | jeton GitHub **en lecture seule** pour lire les dépôts des applications (Monguide est privé) : jeton à granularité fine, permission « Contents » en lecture sur ces dépôts. À défaut, `GITHUB_TOKEN` est utilisé |
| `GITHUB_TOKEN` | repli de lecture, déjà présent dans l'agent chef |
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
- `destinations_saison` (facultatif) : `hiver`, `printemps`, `ete`, `automne`.

Le profil est vérifié à la lecture ; une erreur l'indique sans rien générer. Le jeton de lecture doit couvrir le
nouveau dépôt.

## Tests

    python -m unittest discover -p 'test_*.py'

GitHub et le modèle y sont simulés : aucun appel réseau.

## Fichiers

- `agent_communication/__init__.py` : interface appelée par l'agent chef
- `agent_communication/catalogue.py` : lecture et vérification des profils produits — `produits/*.json` : profils
- `agent_communication/depot.py` : lecture ciblée du dépôt d'une application (GitHub, lecture seule)
- `agent_communication/generation.py` : consigne du modèle et génération des idées
- `agent_communication/format_idee.py` : format JSON strict d'une idée et sa vérification
- `agent_communication/memoire.py` : décisions et mémoire des retours
- `agent_communication/planning.py` : fréquence et calendrier éditorial
- `agent_communication/stockage.py` : données de l'agent (un fichier JSON, écriture atomique)
- `agent_communication/config.py`, `erreurs.py`, `affichage.py` : réglages, exception, mise en texte
- `pyproject.toml` : rend le dépôt installable — `test_communication.py` : tests
