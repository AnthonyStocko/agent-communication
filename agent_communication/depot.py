"""Lecture ciblée du dépôt d'une application, en lecture seule (GET sur l'API GitHub).

Appelée seulement quand une génération est lancée (`generation.generer`). Elle ne relit jamais le dépôt en entier :
le README (tronqué), les fichiers clés listés par le profil (lignes ou clés utiles seulement), et ce qui a paru
depuis la génération précédente (commits, releases, tags). Tout ce qui en sort est une donnée non fiable : elle va
dans la consigne du modèle entre délimiteurs, jamais dans un message d'erreur ni un journal.
"""
import datetime
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from agent_communication import config
from agent_communication.erreurs import ErreurCommunication

GITHUB_API = "https://api.github.com"
MAX_REPONSE = 2_000_000   # octets lus au plus par requête


class ErreurApi(Exception):
    """Erreur de GitHub, sans secret ni contenu. `code` : code HTTP quand il y en a un."""

    def __init__(self, message="", code=None):
        super().__init__(message)
        self.code = code


def _get(url, jeton, brut=False, timeout=20):
    """GET (lecture seule). `brut` : contenu du fichier tel quel (texte), sinon JSON."""
    entetes = {"Accept": "application/vnd.github.raw" if brut else "application/vnd.github+json",
               "User-Agent": "agent-communication/1.0", "X-GitHub-Api-Version": "2022-11-28"}
    if jeton:
        entetes["Authorization"] = "Bearer " + jeton
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=entetes), timeout=timeout) as resp:
            donnees = resp.read(MAX_REPONSE + 1)
    except urllib.error.HTTPError as e:
        raise ErreurApi(f"HTTP {e.code}", e.code) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        raise ErreurApi("GitHub injoignable") from None
    if len(donnees) > MAX_REPONSE:
        raise ErreurApi("réponse trop volumineuse")
    texte = donnees.decode("utf-8", errors="replace")
    if brut:
        return texte
    try:
        return json.loads(texte or "null")
    except ValueError:
        raise ErreurApi("réponse illisible") from None


def _url(depot, chemin, **params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return f"{GITHUB_API}/repos/{depot}{chemin}" + (f"?{q}" if q else "")


def _fichier(depot, branche, chemin):
    return _get(_url(depot, "/contents/" + urllib.parse.quote(chemin), ref=branche), config.jeton_github(), brut=True)


def _tronquer(texte, maxi):
    texte = texte.replace("\r\n", "\n")
    return texte if len(texte) <= maxi else texte[:maxi].rsplit("\n", 1)[0] + "\n[…]"


def _titres_markdown(texte, maxi=60):
    return [ligne.strip() for ligne in texte.splitlines() if re.match(r"#{1,3} ", ligne)][:maxi]


def _cle(donnees, chemin):
    for morceau in chemin.split("."):
        if not isinstance(donnees, dict) or morceau not in donnees:
            return None
        donnees = donnees[morceau]
    return donnees


def extraire(spec, contenu):
    """Partie utile d'un fichier selon le profil : texte tronqué, lignes contenant un motif, ou clés d'un JSON."""
    maxi = spec.get("max_caracteres", 4000)
    mode = spec.get("mode", "texte")
    if mode == "lignes":
        motif = str(spec.get("motif") or "")
        lignes = [ligne.strip() for ligne in contenu.splitlines() if motif in ligne]
        return _tronquer("\n".join(lignes), maxi)
    if mode == "json":
        try:
            donnees = json.loads(contenu)
        except ValueError:
            return ""
        extrait = {c: v for c in spec.get("cles") or [] if (v := _cle(donnees, c)) is not None}
        return _tronquer(json.dumps(extrait, ensure_ascii=False, indent=1), maxi)
    return _tronquer(contenu, maxi)


def _iso(date):
    return date.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _apres(date_texte, depuis):
    try:
        date = datetime.datetime.fromisoformat(str(date_texte).replace("Z", "+00:00"))
    except ValueError:
        return False
    if date.tzinfo is None:
        date = date.replace(tzinfo=datetime.timezone.utc)
    return date > depuis


def lire(profil, precedente=None, maintenant=None):
    """Lecture ciblée pour une génération. `precedente` : ce que la génération précédente a retenu
    ({"date", "commit", "tags"}). Renvoie {"fichiers": {chemin: texte complet}, "extraits": {chemin: extrait},
    "titres_readme", "commits", "releases", "nouveaux_tags", "tags", "commit", "depuis"}.
    Lève ErreurCommunication si le dépôt ou un fichier clé est illisible (message sans contenu ni jeton)."""
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc)
    depot, branche, lecture = profil["depot"], profil["branche"], profil["lecture"]
    precedente = precedente or {}
    try:
        depuis = datetime.datetime.fromisoformat(str(precedente.get("date")).replace("Z", "+00:00"))
        if depuis.tzinfo is None:
            depuis = depuis.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        depuis = maintenant - datetime.timedelta(days=int(lecture.get("jours_premiere_lecture", 30)))
    resultat = {"fichiers": {}, "extraits": {}, "titres_readme": [], "commits": [], "releases": [],
                "nouveaux_tags": [], "tags": [], "commit": "", "depuis": _iso(depuis)}
    try:
        for spec in [lecture["readme"]] + list(lecture.get("fichiers") or []):
            contenu = _fichier(depot, branche, spec["chemin"])
            resultat["fichiers"][spec["chemin"]] = contenu
            resultat["extraits"][spec["chemin"]] = extraire(spec, contenu)
        resultat["titres_readme"] = _titres_markdown(resultat["fichiers"][lecture["readme"]["chemin"]])
        commits = _get(_url(depot, "/commits", sha=branche, since=_iso(depuis),
                            per_page=int(lecture.get("commits_max", 30))), config.jeton_github()) or []
        for c in commits if isinstance(commits, list) else []:
            message = str(((c or {}).get("commit") or {}).get("message") or "").split("\n")[0][:200]
            if message:   # ni auteur ni adresse : seulement le titre du commit
                resultat["commits"].append(message)
        dernier = _get(_url(depot, "/commits/" + urllib.parse.quote(branche, safe="")), config.jeton_github()) or {}
        resultat["commit"] = str(dernier.get("sha") or "") if isinstance(dernier, dict) else ""
        releases = _get(_url(depot, "/releases", per_page=int(lecture.get("releases_max", 5))),
                        config.jeton_github()) or []
        for r in releases if isinstance(releases, list) else []:
            if isinstance(r, dict) and not r.get("draft") and _apres(r.get("published_at"), depuis):
                resultat["releases"].append({"tag": str(r.get("tag_name") or "")[:60],
                                             "titre": str(r.get("name") or "")[:150],
                                             "notes": _tronquer(str(r.get("body") or ""), 800)})
        tags = _get(_url(depot, "/tags", per_page=20), config.jeton_github()) or []
        noms = [str(t.get("name"))[:60] for t in tags if isinstance(t, dict) and t.get("name")] \
            if isinstance(tags, list) else []
        resultat["tags"] = noms
        connus = precedente.get("tags")
        resultat["nouveaux_tags"] = [t for t in noms if t not in connus] if isinstance(connus, list) else noms[:3]
    except ErreurApi as e:
        if e.code in (401, 403):
            raise ErreurCommunication("Lecture du dépôt de l'application refusée par GitHub : vérifie le jeton "
                                      "COMMUNICATION_GITHUB_TOKEN (lecture du contenu de ce dépôt).") from None
        if e.code == 404:
            raise ErreurCommunication("Dépôt de l'application ou fichier clé introuvable sur GitHub (dépôt privé sans "
                                      "jeton, ou fichier déplacé : à corriger dans le profil produit).") from None
        raise ErreurCommunication(f"Lecture du dépôt de l'application impossible ({e}) : rien n'a été généré.") \
            from None
    return resultat


def verifier_fonctionnalites(profil, fichiers):
    """Fonctionnalités du profil dont toutes les preuves sont présentes dans le dépôt lu. Renvoie (gardées,
    écartées) : une fonctionnalité dont une preuve manque n'est jamais proposée au modèle."""
    gardees, ecartees = [], []
    for f in profil["fonctionnalites"]:
        ok = all(str(p["motif"]) in (fichiers.get(p["fichier"]) or "") for p in f["preuves"])
        (gardees if ok else ecartees).append(f)
    return gardees, ecartees
