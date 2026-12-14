"""Configuration de l'agent communication.

Les valeurs viennent de l'agent chef (`configurer`, en mémoire seulement) ou, à défaut, de l'environnement de son
processus. Rien n'est écrit en dur, et aucune valeur n'est jamais écrite sur disque ni dans un message.
"""
import os
import threading

from agent_communication.erreurs import ErreurCommunication

_verrou = threading.Lock()
_etat = {"valeurs": None, "rediger": None, "jeton_ecriture": None}
_NON_FOURNI = object()
MESSAGE_FOURNISSEUR = ("Jeton d'écriture du dépôt du site indisponible : vérifie la GitHub App des agents dans la "
                       "configuration de l'agent chef.")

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
            "aide": "Inutile si la GitHub App des agents est configurée dans l'agent chef (elle fournit un jeton "
                    "d'une heure, limité au dépôt du site). Sinon : jeton à granularité fine limité au seul dépôt "
                    "AnthonyStocko/monguide-site, permission « Contents » en lecture et écriture. Aucun repli sur "
                    "un autre jeton ; sans l'un ni l'autre, rien n'est écrit.",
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


def configurer(valeurs=None, rediger=None, jeton_ecriture=_NON_FOURNI):
    """Donne à l'agent sa configuration (dictionnaire nom -> valeur, gardé en mémoire) et la fonction de rédaction
    du modèle (`rediger(consigne) -> dict`, fournie par l'agent chef). `valeurs=None` : l'environnement est lu.

    `jeton_ecriture(depot) -> str` (facultatif, fourni par l'agent chef) : jeton court d'écriture du seul dépôt
    demandé (GitHub App des agents). Il n'est appelé que pour un dépôt déjà vérifié par perimetre.json et passe
    avant COMMUNICATION_SITE_GITHUB_TOKEN ; None le retire, l'omettre garde le précédent."""
    if jeton_ecriture is not _NON_FOURNI and jeton_ecriture is not None and not callable(jeton_ecriture):
        raise TypeError("jeton_ecriture doit être une fonction (depot) -> jeton.")
    with _verrou:
        if jeton_ecriture is not _NON_FOURNI:
            _etat["jeton_ecriture"] = jeton_ecriture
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


def ecriture_configuree():
    """Un moyen d'écrire dans le dépôt du site existe : fournisseur de l'agent chef ou jeton dédié."""
    return _etat["jeton_ecriture"] is not None or bool(valeur("COMMUNICATION_SITE_GITHUB_TOKEN"))


def jeton_ecriture_fourni():
    """Le jeton d'écriture vient du fournisseur de l'agent chef (jeton d'installation de la GitHub App, demandé
    avec « Contents » en écriture : GitHub l'aurait refusé sans cette permission)."""
    return _etat["jeton_ecriture"] is not None


def jeton_ecriture_site(depot=None):
    """Jeton d'écriture du dépôt du site vitrine `depot` (déjà vérifié par perimetre.json) : celui du fournisseur
    de l'agent chef s'il y en a un (jeton court limité à ce dépôt), sinon COMMUNICATION_SITE_GITHUB_TOKEN. Aucun
    repli sur un jeton aux droits plus larges. Jamais affiché ; l'erreur d'un fournisseur n'est jamais recopiée,
    sauf une ErreurCommunication, déjà prête à afficher."""
    fournisseur = _etat["jeton_ecriture"]
    if fournisseur is not None and depot:
        try:
            jeton = str(fournisseur(depot) or "").strip()
        except ErreurCommunication:
            raise
        except Exception:
            raise ErreurCommunication(MESSAGE_FOURNISSEUR) from None
        if not jeton:
            raise ErreurCommunication(MESSAGE_FOURNISSEUR)
        return jeton
    return valeur("COMMUNICATION_SITE_GITHUB_TOKEN")


def dossier_donnees():
    dossier = valeur("COMMUNICATION_DIR")
    if not dossier:
        dossier = os.path.join(valeur("DATA_DIR") or "donnees", "communication")
    return dossier


def dossier_profils_supplementaires():
    return valeur("COMMUNICATION_PROFILS_DIR")
