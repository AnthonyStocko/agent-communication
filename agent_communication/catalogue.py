"""Profils produits : une application à promouvoir = un fichier JSON déclaratif.

Les profils livrés sont dans `agent_communication/produits/*.json` ; d'autres peuvent être déposés dans le dossier
`COMMUNICATION_PROFILS_DIR`. Ajouter une application ne demande aucun changement du code : seulement un fichier,
vérifié ici à la lecture.
"""
import glob
import json
import os
import re

from agent_communication import config, ecriture, variete
from agent_communication.erreurs import ErreurCommunication
from agent_communication.format_idee import FORMATS

DOSSIER_LIVRES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "produits")
CLE_VALIDE = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
DEPOT_VALIDE = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}")
CHEMIN_VALIDE = re.compile(r"[A-Za-z0-9_.@/+-]{1,200}")
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
SAISONS = ("hiver", "printemps", "ete", "automne")
MODES_LECTURE = ("texte", "lignes", "json")
FREQUENCE_MIN, FREQUENCE_MAX = 1, 14
# D'où viennent les faits d'un thème : moteur de l'application, article de Wikipédia, profil, ou aucun fait précis
SOURCES = ("moteur", "wikipedia", "profil", "general")
MAX_CARACTERES_FICHIER = 20_000


def _erreur(fichier, raison):
    return ErreurCommunication(f"Profil produit {os.path.basename(fichier)} invalide : {raison}.")


def _texte(p, cle, fichier, obligatoire=True):
    v = p.get(cle)
    if not isinstance(v, str) or (obligatoire and not v.strip()):
        raise _erreur(fichier, f"« {cle} » doit être un texte non vide")
    return v.strip()


def _chemin_valide(chemin):
    return isinstance(chemin, str) and bool(CHEMIN_VALIDE.fullmatch(chemin)) and ".." not in chemin.split("/") \
        and not chemin.startswith("/")


def valider(p, fichier="profil"):
    """Vérifie un profil et le renvoie normalisé. Lève ErreurCommunication (sans recopier le contenu)."""
    if not isinstance(p, dict):
        raise _erreur(fichier, "ce n'est pas un objet JSON")
    cle = _texte(p, "cle", fichier)
    if not CLE_VALIDE.fullmatch(cle):
        raise _erreur(fichier, "« cle » : minuscules, chiffres et tirets seulement")
    depot = _texte(p, "depot", fichier)
    if not DEPOT_VALIDE.fullmatch(depot):
        raise _erreur(fichier, "« depot » doit avoir la forme propriétaire/dépôt")
    for c in ("nom", "description", "ton", "appel_action"):
        _texte(p, c, fichier)
    branche = p.get("branche") or "main"
    if not isinstance(branche, str) or not CHEMIN_VALIDE.fullmatch(branche):
        raise _erreur(fichier, "« branche » invalide")
    for c in ("cibles", "reseaux", "hashtags_base"):
        if not isinstance(p.get(c), list) or not all(isinstance(x, str) and x.strip() for x in p[c]):
            raise _erreur(fichier, f"« {c} » doit être une liste de textes")
    if not p["cibles"] or not p["reseaux"]:
        raise _erreur(fichier, "« cibles » et « reseaux » ne peuvent pas être vides")
    freq = p.get("frequence_hebdo", 3)
    if not isinstance(freq, int) or isinstance(freq, bool) or not FREQUENCE_MIN <= freq <= FREQUENCE_MAX:
        raise _erreur(fichier, f"« frequence_hebdo » doit être un entier de {FREQUENCE_MIN} à {FREQUENCE_MAX}")
    creneaux = p.get("creneaux")
    if not isinstance(creneaux, list) or not creneaux:
        raise _erreur(fichier, "« creneaux » doit être une liste non vide")
    for c in creneaux:
        if not isinstance(c, dict) or c.get("jour") not in JOURS or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d",
                                                                                         str(c.get("heure", ""))):
            raise _erreur(fichier, "chaque créneau doit avoir un « jour » (lundi…dimanche) et une « heure » HH:MM")
    if len({(c["jour"], c["heure"]) for c in creneaux}) != len(creneaux):
        raise _erreur(fichier, "deux créneaux identiques")
    lecture = p.get("lecture")
    if not isinstance(lecture, dict) or not isinstance(lecture.get("readme"), dict):
        raise _erreur(fichier, "« lecture.readme » manquant")
    lus = set()
    for f in [lecture["readme"]] + list(lecture.get("fichiers") or []):
        if not isinstance(f, dict) or not _chemin_valide(f.get("chemin")):
            raise _erreur(fichier, "chaque fichier lu doit avoir un « chemin » relatif valide")
        maxi = f.get("max_caracteres", 4000)
        if not isinstance(maxi, int) or isinstance(maxi, bool) or not 100 <= maxi <= MAX_CARACTERES_FICHIER:
            raise _erreur(fichier, f"« max_caracteres » doit être compris entre 100 et {MAX_CARACTERES_FICHIER}")
        if f is not lecture["readme"] and f.get("mode", "texte") not in MODES_LECTURE:
            raise _erreur(fichier, "« mode » de lecture : texte, lignes ou json")
        lus.add(f["chemin"])
    for c, (mini, maxi, defaut) in {"commits_max": (1, 100, 30), "releases_max": (1, 100, 5),
                                    "jours_premiere_lecture": (1, 365, 30)}.items():
        v = lecture.get(c, defaut)
        if not isinstance(v, int) or isinstance(v, bool) or not mini <= v <= maxi:
            raise _erreur(fichier, f"« lecture.{c} » doit être un entier de {mini} à {maxi}")
    fonctions = p.get("fonctionnalites")
    if not isinstance(fonctions, list) or not fonctions:
        raise _erreur(fichier, "« fonctionnalites » doit être une liste non vide")
    cles = set()
    for f in fonctions:
        if not isinstance(f, dict) or not all(isinstance(f.get(c), str) and f[c].strip()
                                               for c in ("cle", "libelle", "description")):
            raise _erreur(fichier, "chaque fonctionnalité a une « cle », un « libelle » et une « description »")
        if f["cle"] in cles:
            raise _erreur(fichier, "deux fonctionnalités ont la même clé")
        cles.add(f["cle"])
        preuves = f.get("preuves")
        if not isinstance(preuves, list) or not preuves:
            raise _erreur(fichier, "chaque fonctionnalité doit avoir au moins une preuve dans le dépôt")
        for pr in preuves:
            if not isinstance(pr, dict) or not isinstance(pr.get("fichier"), str) or pr["fichier"] not in lus \
                    or not isinstance(pr.get("motif"), str) or not pr["motif"].strip():
                raise _erreur(fichier, "chaque preuve cite un fichier lu (README ou « lecture.fichiers ») et un motif")
    villes = _villes(p.get("destinations_saison") or {}, fichier)
    p = dict(p)
    # `destinations_saison` garde sa forme d'origine (noms seuls) ; `villes` porte aussi la région
    p["villes"] = villes
    p["destinations_saison"] = {s: [v["ville"] for v in liste] for s, liste in villes.items()}
    _criteres(p, fichier)
    p["cle"], p["depot"], p["branche"], p["frequence_hebdo"] = cle, depot, branche, freq
    if p.get("site") is not None:
        p["site"] = _site(p["site"], depot, p["nom"].strip(), fichier)
    return p


def _villes(saisons, fichier):
    """Villes par saison : « Ville », ou {"ville": …, "region": …}. Une ville sans région n'est pas contrôlée par
    la règle des régions."""
    message = "« destinations_saison » : hiver, printemps, ete, automne -> listes de villes"
    if not isinstance(saisons, dict):
        raise _erreur(fichier, message)
    villes = {}
    for s, liste in saisons.items():
        if s not in SAISONS or not isinstance(liste, list):
            raise _erreur(fichier, message)
        villes[s] = []
        for v in liste:
            v = {"ville": v, "region": ""} if isinstance(v, str) else v
            if not isinstance(v, dict) or not isinstance(v.get("ville"), str) or not v["ville"].strip() \
                    or not isinstance(v.get("region", ""), str):
                raise _erreur(fichier, message)
            villes[s].append({"ville": v["ville"].strip(), "region": v.get("region", "").strip()})
    return villes


# Réglages de variété : nom -> (minimum, maximum)
_VARIETE_ENTIERS = {"consecutifs_differents": (0, 5), "fenetre": (2, 30), "min_themes": (1, 30), "min_formats": (1, 8),
                    "min_styles": (1, 30), "max_sejour": (0, 30), "ecart_region": (0, 30), "ecart_ville_jours": (0, 365),
                    "sans_reprise": (0, 60), "proximite": (0, 100), "refus_pour_resserrer": (1, 50)}


def _criteres(p, fichier):
    """Critères d'une idée, règles de variété, stories et captures (facultatifs : sans `criteres`, un profil garde
    le fonctionnement simple, sans contrôle de variété). Modifie `p`, déjà copié."""
    criteres = p.get("criteres")
    if criteres is None:
        return
    if not isinstance(criteres, dict) or any(not isinstance(criteres.get(c), dict) or not criteres[c] for c in
                                             ("theme", "angle", "type_accroche", "structure", "style_visuel")):
        raise _erreur(fichier, "« criteres » : theme, angle, type_accroche, structure et style_visuel attendus")
    for t in criteres["theme"].values():
        if not isinstance(t, dict) or not all(isinstance(t.get(c), str) and t[c].strip()
                                              for c in ("libelle", "description", "source")) \
                or t["source"] not in SOURCES:
            raise _erreur(fichier, "chaque thème a un « libelle », une « description » et une « source » connue")
        if any(f not in FORMATS for f in t.get("formats") or []):
            raise _erreur(fichier, "un thème cite un format inconnu")
    for s in criteres["style_visuel"].values():
        if not isinstance(s, dict) or not s.get("formats") or any(f not in FORMATS for f in s["formats"]) \
                or s.get("exige", "") not in ("", "destination", "captures"):
            raise _erreur(fichier, "chaque style visuel a des « formats » connus et « exige » destination ou captures")
    v = p.get("variete")
    if not isinstance(v, dict):
        raise _erreur(fichier, "« variete » est obligatoire avec « criteres »")
    for c, (mini, maxi) in _VARIETE_ENTIERS.items():
        if not isinstance(v.get(c), int) or isinstance(v[c], bool) or not mini <= v[c] <= maxi:
            raise _erreur(fichier, f"« variete.{c} » doit être un entier de {mini} à {maxi}")
    for c in ("seuil_proximite", "seuil_resserre"):
        if not isinstance(v.get(c), (int, float)) or isinstance(v[c], bool) or not 0 < v[c] <= 1:
            raise _erreur(fichier, f"« variete.{c} » doit être compris entre 0 et 1")
    if any(c not in variete.CRITERES for c in v.get("consecutifs_obligatoires") or []) \
            or any(t not in criteres["theme"] for t in v.get("themes_sejour") or []):
        raise _erreur(fichier, "« variete » cite un critère ou un thème inconnu")
    p["variete"] = {"consecutifs_obligatoires": [], "themes_sejour": [], **v}
    stories = p.get("stories_hebdo", 0)
    if not isinstance(stories, int) or isinstance(stories, bool) or not 0 <= stories <= 7:
        raise _erreur(fichier, "« stories_hebdo » doit être un entier de 0 à 7")
    p["stories_hebdo"] = stories
    captures = p.get("captures") or []
    if not isinstance(captures, list) or any(not isinstance(c, dict) or not isinstance(c.get("cle"), str)
                                             or not re.fullmatch(r"[a-z0-9_]{1,40}", c["cle"])
                                             or not isinstance(c.get("ecran"), str) for c in captures):
        raise _erreur(fichier, "chaque capture a une « cle » et un « ecran »")
    p["captures"] = captures


def _site(site, depot_application, nom, fichier):
    """Site vitrine (facultatif) : dépôt où l'agent dépose ses livrables. Il doit faire partie du périmètre
    d'écriture (perimetre.json) et ne jamais être le dépôt de l'application, qui reste en lecture seule."""
    if not isinstance(site, dict):
        raise _erreur(fichier, "« site » doit être un objet")
    depot = site.get("depot")
    if not isinstance(depot, str) or not DEPOT_VALIDE.fullmatch(depot.strip()):
        raise _erreur(fichier, "« site.depot » doit avoir la forme propriétaire/dépôt")
    depot = depot.strip()
    if depot.lower() == depot_application.lower():
        raise _erreur(fichier, "« site.depot » ne peut pas être le dépôt de l'application (lecture seule)")
    if depot.lower() not in (d.lower() for d in ecriture.depots_autorises()):
        raise _erreur(fichier, "« site.depot » hors du périmètre d'écriture de l'agent")
    branche = site.get("branche") or "main"
    if not isinstance(branche, str) or not CHEMIN_VALIDE.fullmatch(branche):
        raise _erreur(fichier, "« site.branche » invalide")
    libelle = site.get("nom") or f"site vitrine de {nom}"
    if not isinstance(libelle, str) or not libelle.strip() or len(libelle) > 100:
        raise _erreur(fichier, "« site.nom » doit être un texte court")
    return {"depot": ecriture.autorise(depot), "branche": branche, "nom": libelle.strip()}


def _fichiers():
    fichiers = sorted(glob.glob(os.path.join(DOSSIER_LIVRES, "*.json")))
    dossier = config.dossier_profils_supplementaires()
    if dossier:
        fichiers += sorted(glob.glob(os.path.join(dossier, "*.json")))
    return fichiers


def charger_tous():
    """Tous les profils, par clé. Un profil invalide ou une clé en double arrête tout (message explicite)."""
    profils = {}
    for fichier in _fichiers():
        try:
            with open(fichier, encoding="utf-8") as f:
                brut = json.load(f)
        except (OSError, ValueError):
            raise _erreur(fichier, "fichier illisible ou JSON mal formé") from None
        p = valider(brut, fichier)
        if p["cle"] in profils:
            raise _erreur(fichier, f"la clé « {p['cle']} » est déjà utilisée par un autre profil")
        profils[p["cle"]] = p
    return profils


def charger(cle):
    cle = str(cle or "").strip().lower()
    profils = charger_tous()
    if not cle and len(profils) == 1:
        return next(iter(profils.values()))
    if cle not in profils:
        connus = ", ".join(sorted(profils)) or "aucun"
        raise ErreurCommunication(f"Produit inconnu. Produits disponibles : {connus}.")
    return profils[cle]
