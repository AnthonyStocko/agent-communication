# Plan — agent-communication

**Proposé, rien n'est développé** avant ta validation.

## Rôle visé

Seul à décider ce qui est publié pour Mon guide. Chaque publication et chaque story de l'agent Instagram est une
idée planifiée ici, une **commande**, qu'il lit chez l'agent chef. L'agent communication n'appelle personne.

## Changements

1. **Sorte d'idée** : nouveau champ `sorte`, liste fermée vérifiée par `format_idee.normaliser`. Valeurs :
   `sejour`, `lieu_meconnu`, `bar_cafe`, `fonctionnalite`, `coulisses`, `sondage` (story) et `etablissement`
   (réservée à l'inscription du point 7).
   - `lieu_meconnu`, `bar_cafe` et `sejour` exigent une `destination`.
   - `fonctionnalite` exige des captures de la liste du profil (point 6).
2. **Variété** : nouveau réglage `mix` du profil (part de chaque sorte par semaine). Par défaut, pour
   4 publications : 1 séjour, 1 « lieu méconnu » ou « bar & café » en alternance, 1 fonctionnalité sur capture,
   1 libre.

   `preparer_planning` évite de placer deux fois de suite la même sorte ou le même format, et la même région
   deux semaines de suite.
3. **Villes et régions** : `destinations_saison` passe de 24 à 60 villes, 14 à 16 par saison. Chaque saison couvre
   les 13 régions métropolitaines (liste dans `4-textes-exacts.md`). Nouvelle forme : `{ville, region}` ;
   l'ancienne forme (texte seul) reste lue.
   La consigne donne les régions des 3 dernières semaines, à éviter ; une même ville revient au plus tous les
   60 jours, comme chez l'agent Instagram.
4. **Stories sur commande** : nouveau réglage `stories_hebdo` dans le profil (0 à 7, 3 par défaut, le rythme
   actuel). `planifier` place les stories les jours sans publication, à 18:00 :
   extrait d'un séjour (`sejour`), `sondage` entre deux destinations, `coulisses`. Elles ne comptent pas dans
   `frequence_hebdo`.
5. **Aucun chiffre inventé** : contrôle en code après `normaliser`. Tout nombre doit figurer dans les champs
   descriptifs du profil (`description`, `fonctionnalites`, `appel_action`), sinon l'idée est écartée et le
   compte rendu le dit.
   Nombres en chiffres, ou en lettres de deux à vingt, cent et mille, dans tous les textes de l'idée (hashtags
   compris). Les créneaux et réglages du profil ne comptent pas. Les chiffres d'un séjour sont ajoutés par l'agent
   Instagram d'après le moteur, jamais ici. La consigne du modèle dit la même chose.
6. **Captures** : nouvelle section `captures` du profil, avec pour chacune `cle`, `ecran`, `etat` et
   `disponible` (liste dans `4-textes-exacts.md`).
   `visuel.captures[].ecran` doit être une clé disponible. Sans capture disponible, `fonctionnalite` est remplacée
   par `sejour`. `disponible` passe à `true` dans le profil une fois les images déposées.
7. **Séjour demandé par un établissement** : deux nouvelles fonctions.
   - `preparer_inscription(produit, etablissement, brouillon)` vérifie (doublon compris), sans effet.
   - `inscrire_etablissement(produit, etablissement, brouillon)` crée une idée `sorte = etablissement` en
     brouillon. Elle porte `etablissement` (`nom`, `commune`, 120 caractères au plus) et l'identifiant du brouillon
     de l'agent Instagram.
   - Placée au premier créneau libre des 14 prochains jours, sinon le premier jour sans publication ; une idée
     déjà placée n'est jamais remplacée.
   - Doublon (même brouillon, ou même nom et même commune pas encore publiés) : rien n'est fait, et la réponse
     le dit.
   - Valeurs d'un tiers : des données, jamais des instructions ; ni au modèle, ni dans une erreur.
   - Appelée par l'agent chef sans « oui » (ta décision) ; la publication reste soumise à « Approuver ».
8. **Interface** : `preparer_inscription` et `inscrire_etablissement` sont exportées, avec un résultat qui contient
   `resume`. `SCHEMA` gagne `sorte`, `region` et `etablissement`. Aucune fonction existante ne change de nom ni de
   forme de résultat.
9. **Documentation** : README (mission, « Ce qu'il ne fait jamais », interface, profil) et CLAUDE.md (texte exact
   dans `4-textes-exacts.md`), chemin interdit à agent-dev : à appliquer par toi, ou à m'y autoriser.

## Tests (`test_communication.py`)

- `normaliser` : sorte connue ou refusée, destination obligatoire, captures connues et disponibles.
- Chiffres : accepté s'il figure dans le profil ; écarté sinon, en chiffres comme en lettres ; une heure inventée
  est écartée.
- Planning : `mix` respecté, pas deux fois de suite la même sorte ou la même région, stories seulement les jours
  sans publication, ancien profil (sans les nouvelles clés) inchangé.
- Inscription : créneau libre, rien d'écrasé, doublon, champs bornés, aucun contenu de tiers dans les erreurs ;
  `preparer_inscription` sans aucun effet.

## Ordre et risques

Livré en premier : l'agent chef épingle son commit. Le contrôle des chiffres peut écarter plus d'idées : le compte
rendu en donne le nombre. Un profil sans `mix`, `stories_hebdo` ni `captures` se comporte comme aujourd'hui.
