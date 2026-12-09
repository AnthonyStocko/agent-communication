"""Calendrier éditorial : fréquence par produit (3 publications par semaine par défaut) et planning de la semaine.

`preparer_planning` propose le planning de la semaine suivante sans rien écrire ; `planifier` l'enregistre.
Le planning ne publie rien : il place des idées (validées d'abord, puis brouillons à valider) sur des créneaux.
"""
import datetime
import re

from agent_communication import catalogue as profils
from agent_communication import stockage
from agent_communication.erreurs import ErreurCommunication
from agent_communication.format_idee import JOURS

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:   # base des fuseaux absente : heure UTC, sans conséquence sur le numéro de semaine
    PARIS = datetime.timezone.utc


def aujourdhui():
    return datetime.datetime.now(PARIS).date()


def semaine_suivante(jour=None):
    jour = jour or aujourdhui()
    annee, numero, _ = (jour + datetime.timedelta(days=7)).isocalendar()
    return f"{annee}-W{numero:02d}"


def _lundi(semaine):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", str(semaine or "").strip().upper())
    if not m:
        raise ErreurCommunication("Semaine attendue au format AAAA-Wnn (ex. 2026-W51).")
    try:
        return datetime.date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
    except ValueError:
        raise ErreurCommunication("Cette semaine n'existe pas.") from None


def frequence(donnees, profil):
    f = donnees["frequences"].get(profil["cle"])
    return f if isinstance(f, int) and not isinstance(f, bool) else profil["frequence_hebdo"]


def _verifier_frequence(par_semaine):
    try:
        n = int(par_semaine)
    except (TypeError, ValueError):
        n = 0
    if str(par_semaine).strip() != str(n) or not profils.FREQUENCE_MIN <= n <= profils.FREQUENCE_MAX:
        raise ErreurCommunication(f"Fréquence attendue : un nombre entier de publications par semaine, de "
                                  f"{profils.FREQUENCE_MIN} à {profils.FREQUENCE_MAX}.")
    return n


def preparer_frequence(produit, par_semaine):
    profil = profils.charger(produit)
    n = _verifier_frequence(par_semaine)
    actuelle = frequence(stockage.lire(), profil)
    return {"resume": f"Je vais régler {profil['nom']} sur {n} publication(s) par semaine (aujourd'hui : {actuelle}).",
            "produit": profil["cle"], "par_semaine": n, "actuelle": actuelle}


def regler_frequence(produit, par_semaine):
    profil = profils.charger(produit)
    n = _verifier_frequence(par_semaine)
    with stockage.modification() as donnees:
        donnees["frequences"][profil["cle"]] = n
    return {"resume": f"{profil['nom']} : {n} publication(s) par semaine, à partir du prochain planning.",
            "produit": profil["cle"], "par_semaine": n}


def _creneaux(profil, n):
    """Les n meilleurs créneaux du profil (ordre du profil = ordre de préférence), puis rangés dans la semaine.
    Au-delà du nombre de créneaux du profil, un jour en reçoit un second, à une autre heure du profil."""
    base = profil["creneaux"]
    heures = list(dict.fromkeys(c["heure"] for c in base))
    choisis, pris = [], set()
    for i in range(n):
        c = dict(base[i % len(base)])
        if i >= len(base):   # au-delà du profil : une autre heure du profil, libre ce jour-là si possible
            libres = [h for h in heures[1:] + heures[:1] if (c["jour"], h) not in pris]
            c["heure"] = libres[0] if libres else c["heure"]
        pris.add((c["jour"], c["heure"]))
        choisis.append(c)
    return sorted(choisis, key=lambda c: (JOURS.index(c["jour"]), c["heure"]))


def _proposer(donnees, profil, semaine):
    lundi = _lundi(semaine)
    n = frequence(donnees, profil)
    # idées déjà placées sur une autre semaine (celle-ci sera remplacée)
    deja = {e["id"] for s, plan in (donnees["calendrier"].get(profil["cle"]) or {}).items() if s != semaine
            for e in plan if e.get("id")}
    candidates = [i for i in donnees["idees"].values()
                  if i["produit"] == profil["cle"] and i["statut"] in ("approved", "draft") and i["id"] not in deja]
    candidates.sort(key=lambda i: (i["statut"] != "approved", i["cree_le"]))
    creneaux = _creneaux(profil, n)
    reserves = {(c["jour"], c["heure"]) for c in creneaux}
    plan, pris = [], set()
    for c in creneaux:
        date = lundi + datetime.timedelta(days=JOURS.index(c["jour"]))
        # idée dont le créneau conseillé tombe ce jour-là, sinon la première disponible
        choix = next((i for i in candidates if i["creneau"]["jour"] == c["jour"]), None) or \
            (candidates[0] if candidates else None)
        if choix:
            candidates.remove(choix)
        heure = choix["creneau"]["heure"] if choix and choix["creneau"]["jour"] == c["jour"] else c["heure"]
        # jamais deux publications à la même heure le même jour : l'heure conseillée par l'idée ne prend ni une heure
        # déjà prise ni celle réservée à un autre créneau de ce jour
        if (c["jour"], heure) in pris or (heure != c["heure"] and (c["jour"], heure) in reserves):
            heure = c["heure"]
        pris.add((c["jour"], heure))
        plan.append({"date": date.isoformat(), "jour": c["jour"], "heure": heure,
                     "id": choix["id"] if choix else "", "statut": choix["statut"] if choix else "",
                     "format": choix["format"] if choix else "", "accroche": choix["accroche"] if choix else ""})
    return plan


def _texte_plan(profil, semaine, plan):
    manquantes = sum(1 for p in plan if not p["id"])
    a_valider = sum(1 for p in plan if p["statut"] == "draft")
    resume = f"Planning {profil['nom']}, semaine {semaine} : {len(plan)} publication(s)."
    if a_valider:
        resume += f" {a_valider} idée(s) encore à valider."
    if manquantes:
        resume += f" {manquantes} créneau(x) sans idée : lance une génération."
    return resume


def preparer_planning(produit, semaine=None):
    """Propose le planning d'une semaine (par défaut la suivante) sans rien écrire."""
    profil = profils.charger(produit)
    semaine = semaine or semaine_suivante()
    donnees = stockage.lire()
    plan = _proposer(donnees, profil, semaine)
    resume = _texte_plan(profil, semaine, plan)
    if semaine in (donnees["calendrier"].get(profil["cle"]) or {}):
        resume += " Elle a déjà un planning : il sera remplacé."
    return {"resume": resume, "produit": profil["cle"], "semaine": semaine, "planning": plan}


def planifier(produit, semaine=None):
    """Enregistre le planning proposé (après confirmation). Un planning existant pour cette semaine est remplacé."""
    profil = profils.charger(produit)
    semaine = semaine or semaine_suivante()
    with stockage.modification() as donnees:
        plan = _proposer(donnees, profil, semaine)
        donnees["calendrier"].setdefault(profil["cle"], {})[semaine] = plan
    return {"resume": "Enregistré. " + _texte_plan(profil, semaine, plan), "produit": profil["cle"],
            "semaine": semaine, "planning": plan}


def lire(produit=None, semaine=None):
    """Calendrier enregistré (lecture seule), avec le statut à jour de chaque idée."""
    donnees = stockage.lire()
    tous = profils.charger_tous()
    cles = [profils.charger(produit)["cle"]] if produit else sorted(tous)
    semaines = []
    for cle in cles:
        for s, plan in sorted((donnees["calendrier"].get(cle) or {}).items()):
            if semaine and s != semaine:
                continue
            lignes = []
            for p in plan:
                idee = donnees["idees"].get(p.get("id") or "")
                lignes.append({**p, "statut": idee["statut"] if idee else "", "accroche":
                               idee["accroche"] if idee else p.get("accroche", "")})
            semaines.append({"produit": cle, "semaine": s, "planning": lignes})
    if not semaines:
        return {"resume": "Aucun planning enregistré.", "semaines": []}
    return {"resume": f"{len(semaines)} semaine(s) planifiée(s).", "semaines": semaines}
