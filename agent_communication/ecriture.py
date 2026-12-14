"""Écriture dans le dépôt du site vitrine, et nulle part ailleurs.

Seule écriture de l'agent en dehors de ses propres données : déposer ses livrables (CHARTE.md, textes du site,
DECISIONS.md) dans un dépôt de `perimetre.json` (aujourd'hui le seul AnthonyStocko/monguide-site). Cette liste est
livrée avec le paquet et n'est lue nulle part ailleurs : ni un profil, ni la configuration ne peuvent l'élargir.
Chaque appel vérifie le dépôt visé ; le dépôt d'une application (Monguide) n'y figure jamais et reste en lecture
seule (depot.py, autre jeton).

Jeton : celui que fournit l'agent chef (GitHub App des agents : jeton d'une heure, « Contents » en écriture sur le
seul dépôt demandé, après la vérification du périmètre ci-dessous), sinon COMMUNICATION_SITE_GITHUB_TOKEN (jeton à
granularité fine, « Contents » en lecture et écriture sur le seul dépôt du site), sans repli sur un autre jeton. Une livraison = un seul commit sur la branche du site
(API Git : arbre, commit, avance de la branche sans forcer). Aucun fichier n'est jamais supprimé. Ce qui revient
de GitHub n'apparaît jamais dans un message.
"""
import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from agent_communication import config
from agent_communication.depot import MAX_REPONSE, ErreurApi
from agent_communication.erreurs import ErreurCommunication

GITHUB_API = "https://api.github.com"
FICHIER_PERIMETRE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perimetre.json")
METHODES = ("GET", "POST", "PATCH", "PUT")   # jamais DELETE
SHA_VALIDE = re.compile(r"[0-9a-f]{40}")
CHEMIN_VALIDE = re.compile(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*")
MESSAGE_SANS_JETON = ("Aucun moyen d'écrire dans le dépôt du site : configure la GitHub App des agents dans l'agent "
                      "chef, ou COMMUNICATION_SITE_GITHUB_TOKEN (jeton GitHub à granularité fine, permission "
                      "« Contents » en lecture et écriture sur le seul dépôt du site vitrine).")


def depots_autorises():
    """Dépôts où l'agent peut écrire, lus dans perimetre.json (livré avec le paquet)."""
    try:
        with open(FICHIER_PERIMETRE, encoding="utf-8") as f:
            depots = json.load(f).get("depots_ecriture")
    except (OSError, ValueError, AttributeError):
        return ()
    if not isinstance(depots, list):
        return ()
    return tuple(d for d in depots if isinstance(d, str) and d.strip())


def autorise(depot):
    """Nom exact du dépôt s'il fait partie du périmètre d'écriture (comparaison sans casse), sinon refus."""
    voulu = str(depot or "").strip().lower()
    for d in depots_autorises():
        if d.lower() == voulu:
            return d
    raise ErreurCommunication("Écriture refusée : l'agent communication n'écrit que dans "
                              + (", ".join(depots_autorises()) or "aucun dépôt") + ".")


def _appel(methode, url, jeton, corps=None, brut=False, timeout=30):
    """Requête GitHub. `brut` : contenu d'un fichier tel quel (texte), sinon JSON."""
    entetes = {"Accept": "application/vnd.github.raw" if brut else "application/vnd.github+json",
               "User-Agent": "agent-communication/1.0", "X-GitHub-Api-Version": "2022-11-28",
               "Authorization": "Bearer " + jeton}
    donnees = None
    if corps is not None:
        donnees = json.dumps(corps, ensure_ascii=False).encode("utf-8")
        entetes["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=donnees, headers=entetes, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            lu = resp.read(MAX_REPONSE + 1)
    except urllib.error.HTTPError as e:
        raise ErreurApi(f"HTTP {e.code}", e.code) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        raise ErreurApi("GitHub injoignable") from None
    if len(lu) > MAX_REPONSE:
        raise ErreurApi("réponse trop volumineuse")
    texte = lu.decode("utf-8", errors="replace")
    if brut:
        return texte
    try:
        return json.loads(texte or "null")
    except ValueError:
        raise ErreurApi("réponse illisible") from None


def _api(depot, methode, chemin, corps=None, brut=False, **params):
    """Seule porte vers GitHub de ce module : dépôt vérifié à chaque appel, méthode limitée, jeton dédié."""
    depot = autorise(depot)
    if methode not in METHODES:
        raise ErreurCommunication("Opération refusée sur le dépôt du site.")
    jeton = config.jeton_ecriture_site(depot)   # après autorise : jamais demandé pour un autre dépôt
    if not jeton:
        raise ErreurCommunication(MESSAGE_SANS_JETON)
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return _appel(methode, f"{GITHUB_API}/repos/{depot}{chemin}" + (f"?{q}" if q else ""), jeton, corps, brut)


def _chemin(chemin):
    if not isinstance(chemin, str) or not CHEMIN_VALIDE.fullmatch(chemin) or ".." in chemin.split("/"):
        raise ErreurCommunication("Chemin de fichier refusé pour le dépôt du site.")
    return urllib.parse.quote(chemin)


def _sha(valeur):
    valeur = str(valeur or "")
    if not SHA_VALIDE.fullmatch(valeur):
        raise ErreurApi("réponse illisible")
    return valeur


def message_erreur(e, depot):
    """Message prêt à afficher pour une erreur de GitHub sur le dépôt du site (code HTTP seulement)."""
    if e.code in (401, 403):
        return (f"Écriture refusée par GitHub sur {depot} (HTTP {e.code}) : vérifie le jeton d'écriture (GitHub App des agents ou "
                "COMMUNICATION_SITE_GITHUB_TOKEN, « Contents » en lecture et écriture sur ce dépôt) et que la branche n'exige pas de pull request.")
    if e.code == 404:
        return (f"Dépôt du site {depot} ou sa branche introuvable : dépôt à créer, ou jeton sans accès à ce "
                "dépôt.")
    if e.code in (409, 422):
        return "Le dépôt du site a changé pendant l'écriture : relance la livraison."
    return f"Dépôt du site {depot} inaccessible ({e})."


def verifier_acces(depot):
    """Le dépôt du site existe et le jeton peut y écrire, avant toute rédaction (lecture seule). Lève ErreurApi
    (404 : dépôt absent ou invisible ; 403 : jeton sans écriture). Le champ `permissions.push` de GitHub ne vaut que
    pour un jeton personnel : avec un jeton d'installation de GitHub App (fourni par l'agent chef), il peut valoir
    false alors que l'App écrit ; ce jeton a déjà été obtenu avec « Contents » en écriture, le champ est ignoré."""
    infos = _api(depot, "GET", "")
    if config.jeton_ecriture_fourni():
        return
    if isinstance(infos, dict) and (infos.get("permissions") or {}).get("push") is False:
        raise ErreurApi("HTTP 403", 403)


def lire_fichier(depot, branche, chemin):
    """Contenu d'un fichier du site (texte), ou None s'il n'existe pas (ou si le dépôt est encore vide)."""
    try:
        return _api(depot, "GET", "/contents/" + _chemin(chemin), brut=True, ref=branche)
    except ErreurApi as e:
        if e.code in (404, 409):
            return None
        raise


def lister(depot, branche, dossier):
    """Chemins des fichiers d'un dossier du site ([] s'il n'existe pas)."""
    try:
        liste = _api(depot, "GET", "/contents/" + _chemin(dossier), ref=branche)
    except ErreurApi as e:
        if e.code in (404, 409):
            return []
        raise
    if not isinstance(liste, list):
        return []
    return [str(x.get("path")) for x in liste
            if isinstance(x, dict) and x.get("type") == "file" and isinstance(x.get("path"), str)]


def ecrire(depot, branche, fichiers, message):
    """Crée ou met à jour `fichiers` ({chemin: texte}) en un seul commit sur `branche`. Renvoie son sha.
    La branche avance sans forcer : si elle a bougé entre-temps, rien n'est modifié (ErreurApi 409/422)."""
    if not fichiers:
        raise ErreurCommunication("Rien à écrire dans le dépôt du site.")
    for chemin in fichiers:
        _chemin(chemin)
    branche_url = urllib.parse.quote(branche, safe="")
    try:
        ref = _api(depot, "GET", f"/git/ref/heads/{branche_url}")
    except ErreurApi as e:
        if e.code != 409:   # 409 : dépôt encore vide, sans aucun commit
            raise
        # Dépôt vide : l'API Git ne peut pas y créer le premier commit ; l'API des contenus, si.
        (premier, texte), *reste = fichiers.items()
        r = _api(depot, "PUT", "/contents/" + _chemin(premier),
                 {"message": message, "content": base64.b64encode(texte.encode("utf-8")).decode("ascii")})
        sha = _sha(((r or {}).get("commit") or {}).get("sha") if isinstance(r, dict) else "")
        if not reste:
            return sha
        fichiers = dict(reste)
        ref = _api(depot, "GET", f"/git/ref/heads/{branche_url}")
    parent = _sha(((ref or {}).get("object") or {}).get("sha") if isinstance(ref, dict) else "")
    commit = _api(depot, "GET", f"/git/commits/{parent}")
    base = _sha(((commit or {}).get("tree") or {}).get("sha") if isinstance(commit, dict) else "")
    arbre = _api(depot, "POST", "/git/trees", {"base_tree": base, "tree": [
        {"path": chemin, "mode": "100644", "type": "blob", "content": texte} for chemin, texte in fichiers.items()]})
    arbre = _sha(arbre.get("sha") if isinstance(arbre, dict) else "")
    nouveau = _api(depot, "POST", "/git/commits", {"message": message, "tree": arbre, "parents": [parent]})
    nouveau = _sha(nouveau.get("sha") if isinstance(nouveau, dict) else "")
    _api(depot, "PATCH", f"/git/refs/heads/{branche_url}", {"sha": nouveau, "force": False})
    return nouveau
