# Plan — agent-communication

**Validé le 17 décembre 2026 ; ce dépôt est fait** (étape 1). Listes et seuils exacts : `4-textes-exacts.md` (F, I).

## Rôle visé

Chaque publication et story de Mon guide est une idée planifiée ici, une **commande**, lue par l'agent Instagram
chez l'agent chef. Il n'appelle personne.

## Changements

1. **5 critères par idée**, vérifiés par `normaliser` (listes fermées, idée écartée sinon) : `theme`, `format`,
   `angle`, `style_visuel` (= gabarit de l'agent Instagram), `type_accroche`. Plus `structure` (plan du texte) et
   `region`. `theme` remplace la « sorte » du plan précédent. Listes dans le profil (`criteres`), pas dans le
   code ; seul `format` reste commun. Un thème de lieu ou de séjour exige une `destination`.
2. **Règles de variété en code** (nouveau `variete.py`, fonctions pures ; paramètres `variete` du profil).
   Historique : publications du fil servies ou planifiées, par date.
   - Deux publications consécutives diffèrent sur 4 critères sur 5 au moins, dont `theme` et `style_visuel`.
   - Toute fenêtre de 9 publications : 5 thèmes, 3 formats, 4 styles au moins ; 3 « séjour » au plus (`sejour`
     et `etablissement`). Une fenêtre incomplète doit rester réalisable.
   - Une région ne revient pas dans les 5 publications suivantes.
   - Rien de repris des 10 dernières : ni accroche, ni structure (squelette calculé du texte), ni appel à
     l'action (comparaison normalisée).
   - Une idée trop proche de l'une des 30 dernières est écartée puis **régénérée** (2 nouvelles demandes au
     modèle au plus), sinon le créneau reste vide et le compte rendu le dit.

   Appliquées par `generer`, `planifier`, `choisir`, `inscrire_etablissement` ; le modèle les reçoit, le code
   décide. Elles remplacent le réglage `mix` du plan précédent.
3. **9 prochaines publications, 2 idées par créneau** : le planning couvre toujours les 9 prochains créneaux
   du fil (fréquence inchangée). Chaque créneau porte deux idées conformes ; la première est retenue par défaut.
4. **Choix et refus** (tableau de bord de l'agent chef) :
   - `apercu(produit)`, lecture seule : les 9 créneaux, leurs 2 idées et critères, l'état des règles.
   - `preparer_choix` / `choisir(produit, date, heure, id)` : refusé, règle en cause citée, si le choix casse
     une règle avec les voisins. L'idée non choisie revient en réserve, sans compter comme un refus.
   - Première idée retenue d'office à J-2 (exception « promotion » élargie, annexe A).
   - Motif prêt à l'emploi « trop ressemblant » : l'idée refusée entre dans la comparaison des 30 ; après
     3 refus de ce motif en 30 jours, le seuil de proximité se resserre (50 % → 40 %).
5. **Villes** : 60 villes `{ville, region}`, 13 régions par saison (annexe E) ; ancienne forme lue ; une ville
   revient au plus tous les 60 jours.
6. **Stories** : `stories_hebdo` (0 à 7, 3 par défaut, hors `frequence_hebdo`), les jours sans publication
   à 18:00 (extrait, `sondage`, `coulisses`) ; hors règles des 9, sans accroche ni appel à l'action des 10 dernières.
7. **Aucun chiffre inventé** : tout nombre d'une idée, hashtags compris (chiffres, ou deux à vingt, cent,
   mille) doit figurer dans `description`, `fonctionnalites` ou `appel_action` du profil, sinon elle est écartée.
8. **Captures** : section `captures` du profil (annexe D) ; un visuel ne cite que des clés disponibles ; sans
   capture, le thème `fonctionnalite` n'est pas proposé.
9. **Séjour d'un établissement** : `preparer_inscription` (sans effet) puis `inscrire_etablissement` (agent chef,
   sans « oui ») : idée `etablissement` en brouillon, nom et commune (120 caractères au plus), identifiant du
   brouillon Instagram ; premier créneau **conforme aux règles** des 14 jours, sinon des 28, signalé ; rien n'est
   remplacé ; doublon refusé ; valeurs d'un tiers = données.
10. **Lot de validation** : les 9 premières commandes choisies (voir agent Instagram).
11. **Interface** : `apercu`, `preparer_choix`, `choisir`, `preparer_inscription`, `inscrire_etablissement`,
    chacune avec `resume` ; `SCHEMA` gagne les nouveaux champs ; rien d'existant ne change de nom ni de forme.
    README et CLAUDE.md (annexe A ; chemin aussi interdit par le cadre d'agent-dev : verrou à lever pour ce run,
    sinon c'est à toi de coller le texte).

## Tests (`test_communication.py`)

- Critère hors liste refusé.
- Chaque règle à la limite et au-delà : 3 critères différents, même thème ou style consécutifs, 4 thèmes ou
  4 « séjour » sur 9, région au 5e post, accroche, squelette ou appel à l'action au 10e, idée trop proche
  régénérée puis créneau vide.
- Choix : 2 idées par créneau, choix contraire refusé, choix d'office à J-2, refus « trop ressemblant ».
- Chiffres, captures, stories, inscription ; chaque `preparer_...` sans aucun effet.

## Ordre

Livré en premier. Un créneau laissé vide par les règles est signalé, avec la règle en cause. Un profil sans
`criteres`, `stories_hebdo` ni `captures` se comporte comme aujourd'hui.
