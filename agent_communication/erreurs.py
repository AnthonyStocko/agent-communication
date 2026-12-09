"""Exception de l'agent communication."""


class ErreurCommunication(Exception):
    """Demande refusée ou impossible. Le message est prêt à afficher : jamais de secret, jamais de contenu
    reçu d'un tiers (dépôt, modèle)."""
