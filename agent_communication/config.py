"""Configuration de l'agent communication.

Les valeurs viennent de l'agent chef (`configurer`, en mémoire seulement) ou, à défaut, de l'environnement de son
processus. Rien n'est écrit en dur, et aucune valeur n'est jamais écrite sur disque ni dans un message.
"""
import os
import threading

_verrou = threading.Lock()
_etat = {"valeurs": None, "rediger": None}

# Réglages lus par l'agent : schéma publié pour la carte « Configuration » de l'agent chef (noms et aides
# seulement, jamais de valeur). DATA_DIR et GITHUB_TOKEN, déjà réglés pour l'agent chef, sont aussi lus.
SCHEMA_CONFIGURATION = {
    "agent": "communication",
    "description": "Réglages de l'agent communication (bibliothèque exécutée dans l'agent chef).",
    "champs": {
        "COMMUNICATION_GITHUB_TOKEN": {
            "libelle": "Jeton GitHub de lecture des dépôts des applications",
            "secret": True,
            "obligatoire": False,
            "aide": "Jeton à granularité fine, « Contents » en lecture seule sur les dépôts des applications promues "
                    "(Monguide est privé). À défaut, GITHUB_TOKEN de l'agent chef est utilisé.",
        },
        "COMMUNICATION_SITE_GITHUB_TOKEN": {
            "libelle": "Jeton GitHub d'écriture du dépôt du site vitrine",
            "secret": True,
            "obligatoire": False,
            "aide": "Jeton à granularité fine limité au seul dépôt AnthonyStocko/monguide-site, permission "
                    "« Contents » en lecture et écriture : l'agent y dépose CHARTE.md, les textes du site et "
                    "DECISIONS.md. Aucun repli sur un autre jeton ; sans lui, rien n'est écrit.",
        },
        "COMMUNICATION_DIR": {
            "libelle": "Dossier des données de l'agent communication",
            "secret": False,
            "obligatoire": False,
            "aide": "Idées, calendrier et mémoire des retours. Par défaut : DATA_DIR/communication.",
        },
        "COMMUNICATION_PROFILS_DIR": {
            "libelle": "Dossier de profils produits supplémentaires",
            "secret": False,
            "obligatoire": False,
            "aide": "Fichiers *.json, un par application, en plus de ceux livrés avec l'agent.",
        },
    },
}


def configurer(valeurs=None, rediger=None):
    """Donne à l'agent sa configuration (dictionnaire nom -> valeur, gardé en mémoire) et la fonction de rédaction
    du modèle (`rediger(consigne) -> dict`, fournie par l'agent chef). `valeurs=None` : l'environnement est lu."""
    with _verrou:
        _etat["valeurs"] = None if valeurs is None else {str(k): str(v) for k, v in dict(valeurs).items()
                                                         if v is not None}
        if rediger is not None:
            _etat["rediger"] = rediger


def valeur(nom, defaut=""):
    """Valeur d'un réglage : configuration donnée par l'agent chef, sinon environnement du processus."""
    valeurs = _etat["valeurs"]
    if valeurs is not None and str(valeurs.get(nom, "")).strip():
        return str(valeurs[nom]).strip()
    return (os.getenv(nom) or defaut).strip()


def redacteur():
    return _etat["rediger"]


def jeton_github():
    """Jeton de lecture GitHub : COMMUNICATION_GITHUB_TOKEN, à défaut GITHUB_TOKEN. Jamais affiché."""
    return valeur("COMMUNICATION_GITHUB_TOKEN") or valeur("GITHUB_TOKEN")


def jeton_ecriture_site():
    """Jeton d'écriture du dépôt du site vitrine : COMMUNICATION_SITE_GITHUB_TOKEN seulement (aucun repli, pour ne
    jamais écrire avec un jeton aux droits plus larges). Jamais affiché."""
    return valeur("COMMUNICATION_SITE_GITHUB_TOKEN")


def dossier_donnees():
    dossier = valeur("COMMUNICATION_DIR")
    if not dossier:
        dossier = os.path.join(valeur("DATA_DIR") or "donnees", "communication")
    return dossier


def dossier_profils_supplementaires():
    return valeur("COMMUNICATION_PROFILS_DIR")
