# Décisions — agent communication (dépôt)

Choix pris seul par l'agent développeur, avec leur raison. Les plus récents en haut.

## 2026-12-17 · plan « commandes » validé par l'utilisatrice, étape 1 (ce dépôt)

- **Décision** (utilisatrice) : le plan de `docs/plan-commandes/` est validé. S'y ajoutent trois thèmes : `anecdote`
  (« Le saviez-vous », article de Wikipédia cité en source), `conseil_voyage` (sans parler de l'application) et `jeu`.
  **Raison** : les publications proposées n'étaient que des séjours que Mon guide pourrait générer.
- **Décision** : une fonctionnalité n'est obligatoire que pour les thèmes qui parlent de l'application.
  **Raison** : sinon toute publication redeviendrait une publicité.
- **Décision** : `planifier(produit, prochaines=9)` complète les 9 prochains créneaux ; sans `prochaines`, rien ne change.
  **Raison** : l'agent chef en service continue de fonctionner jusqu'à sa propre mise à jour.
- **Décision** : la proximité de deux textes se mesure sur leur taille moyenne, pas sur le plus court.
  **Raison** : un texte court partage vite la moitié de ses mots avec un long, sans lui ressembler.
- **Décision** : les 19 captures sont déclarées `"disponible": false`.
  **Raison** : elles ne sont pas fournies ; le thème « fonctionnalité » attend la première.

## 2026-12-15 · agent développeur (plan de la demande 58aca162, en attente de validation)

- **Décision** : le plan est déposé dans `docs/plan-commandes/`, un fichier par dépôt.
  **Raison** : le compte rendu envoyé à l'agent chef est coupé à 6 000 caractères.
- **Décision** : le séjour d'un établissement est inscrit au calendrier de l'agent communication, par l'agent chef.
  **Raison** : c'est le seul calendrier éditorial, et l'agent chef reste le seul intermédiaire.
- **Décision** : les chiffres admis sont ceux des champs descriptifs du profil, sans les créneaux ni les réglages.
  **Raison** : les heures des créneaux ne sont pas des faits sur l'application.
- **Décision** : les captures sont rangées dans le dépôt de l'agent Instagram, et leurs clés listées dans le profil.
  **Raison** : c'est lui qui rend les visuels ; l'agent communication n'y lit rien.
- **Décision** : 3 stories par semaine sur commande par défaut. Mélange par défaut : séjour, « lieu méconnu » ou
  « bar & café » en alternance, fonctionnalité de l'application, sujet libre.
  **Raison** : on garde le rythme actuel tout en variant les sujets.
- **Décision** : un « lieu méconnu » est pris dans les catégories Petit patrimoine, Point de vue, Producteur ou
  Espace naturel du séjour du moteur.
  **Raison** : aucune donnée de fréquentation n'existe ; rien n'est inventé.
- **Décision** : au plus 5 inscriptions d'établissement par jour, sans confirmation.
  **Raison** : éviter un emballement sur une action sans « oui ».
- **Décision** : la création de sujets par l'agent Instagram n'est coupée qu'après un premier brouillon tiré d'une
  commande.
  **Raison** : pas de coupure des publications pendant le passage.
- **Décision** : aucun secret modifié (AGENT_URL d'agent-dev).
  **Raison** : la demande réserve ce choix à l'utilisatrice.
