"""Décisions sur les idées et mémoire des retours, pour affiner les générations suivantes.

Valider, éditer, refuser (motif court obligatoire) ou marquer publiée se fait en deux temps : `preparer_decision`
vérifie sans rien écrire, `decider` enregistre. Chaque décision est retenue dans la mémoire du produit (décision,
motif de refus, différences entre le texte proposé et la version modifiée) ; `lecons` en tire ce qui est donné au
modèle à la génération suivante.
"""
import collections
import datetime
import difflib
import re

from agent_communication import catalogue as profils
from agent_communication import format_idee as schema
from agent_communication import planning, stockage
from agent_communication.erreurs import ErreurCommunication

DECISIONS = {"valider": "approved", "editer": None, "refuser": "rejected", "publier": "published"}
# Statuts de départ autorisés pour chaque décision
DEPART = {"valider": ("draft", "rejected"), "editer": ("draft", "approved"), "refuser": ("draft", "approved"),
          "publier": ("approved",)}
MOTIF_MAX = 80
MAX_DECISIONS = 300        # décisions gardées par produit
MAX_MODIFICATIONS = 50     # différences de texte gardées par produit
MAX_TEXTE_MEMOIRE = 1000


def _maintenant():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _verifier(donnees, id_idee, decision, texte, motif):
    decision = str(decision or "").strip().lower()
    if decision not in DECISIONS:
        raise ErreurCommunication("Décision inconnue : valider, editer, refuser ou publier.")
    idee = donnees["idees"].get(str(id_idee or "").strip())
    if not idee:
        raise ErreurCommunication("Idée introuvable.")
    if idee["statut"] not in DEPART[decision]:
        raise ErreurCommunication(f"Impossible de {decision} une idée au statut « {idee['statut']} ».")
    nouveau_texte = None
    if texte is not None and str(texte).strip() and decision in ("valider", "editer"):
        try:
            nouveau_texte = schema._texte(texte, schema.MAX["long"], nom="texte")
        except schema.IdeeInvalide as e:
            raise ErreurCommunication(f"Texte refusé : {e}.") from None
    if decision == "editer" and (nouveau_texte is None or nouveau_texte == idee["texte"]):
        raise ErreurCommunication("Pour éditer, donne le nouveau texte (différent de l'actuel).")
    motif_propre = ""
    if decision == "refuser":
        motif_propre = re.sub(r"\s+", " ", str(motif or "")).strip()
        if not motif_propre:
            raise ErreurCommunication("Un motif court est obligatoire pour refuser une idée "
                                      "(ex. « trop commercial », « pas prêt », « format trop long »).")
        if len(motif_propre) > MOTIF_MAX:
            raise ErreurCommunication(f"Motif trop long : {MOTIF_MAX} caractères au plus.")
    return decision, idee, nouveau_texte, motif_propre


def preparer_decision(id_idee, decision, texte=None, motif=None):
    """Vérifie la décision sans rien écrire. Renvoie {"resume", "id", "decision", ...}."""
    decision, idee, nouveau_texte, motif = _verifier(stockage.lire(), id_idee, decision, texte, motif)
    phrases = {"valider": "valider", "editer": "remplacer le texte de", "refuser": "refuser",
               "publier": "marquer comme publiée"}
    resume = f"Je vais {phrases[decision]} l'idée {idee['id']} ({idee['format']}, « {idee['accroche']} »)"
    if motif:
        resume += f", motif : « {motif} »"
    if nouveau_texte is not None:
        resume += f", avec ton texte modifié ({len(nouveau_texte)} caractères)"
    resume += ". La décision sera retenue pour les prochaines générations. Rien n'est publié sur les réseaux."
    return {"resume": resume, "id": idee["id"], "decision": decision, "motif": motif,
            "texte_modifie": nouveau_texte is not None}


def _differences(avant, apres):
    """Différences mot à mot, courtes, et quelques mesures utiles au modèle."""
    a, b = avant.split(), apres.split()
    retires, ajoutes = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("delete", "replace"):
            retires.append(" ".join(a[i1:i2]))
        if op in ("insert", "replace"):
            ajoutes.append(" ".join(b[j1:j2]))
    emojis = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")
    return {"retire": " | ".join(retires)[:500], "ajoute": " | ".join(ajoutes)[:500],
            "longueur_avant": len(avant), "longueur_apres": len(apres),
            "emojis_avant": len(emojis.findall(avant)), "emojis_apres": len(emojis.findall(apres)),
            "points_exclamation_avant": avant.count("!"), "points_exclamation_apres": apres.count("!")}


def decider(id_idee, decision, texte=None, motif=None):
    """Enregistre la décision (après confirmation) et la retient dans la mémoire du produit."""
    with stockage.modification() as donnees:
        decision, idee, nouveau_texte, motif = _verifier(donnees, id_idee, decision, texte, motif)
        avant = idee["texte"]
        if nouveau_texte is not None:
            idee["texte"] = nouveau_texte
        if DECISIONS[decision]:
            idee["statut"] = DECISIONS[decision]
        idee["motif_refus"] = motif if decision == "refuser" else ("" if decision == "valider" else idee["motif_refus"])
        idee["modifie_le"] = _maintenant()
        if decision == "publier":
            idee["publie_le"] = idee["modifie_le"]
        memoire = donnees["memoire"].setdefault(idee["produit"], {"decisions": [], "modifications": []})
        memoire["decisions"].append({"date": idee["modifie_le"], "id": idee["id"], "decision": decision,
                                     "format": idee["format"], "objectif": idee["objectif"], "motif": motif,
                                     "fonctionnalites": idee.get("fonctionnalites", [])})
        del memoire["decisions"][:-MAX_DECISIONS]
        if decision == "refuser" and idee["produit"] in (tous := profils.charger_tous()):
            planning.liberer(donnees, tous[idee["produit"]], idee["id"])
        # le texte d'un séjour demandé par un établissement cite un tiers : jamais donné au modèle en exemple
        if nouveau_texte is not None and nouveau_texte != avant and not idee.get("etablissement"):
            memoire["modifications"].append({
                "date": idee["modifie_le"], "id": idee["id"], "format": idee["format"],
                "propose": idee.get("texte_propose", avant)[:MAX_TEXTE_MEMOIRE],
                "modifie": nouveau_texte[:MAX_TEXTE_MEMOIRE], **_differences(avant, nouveau_texte)})
            del memoire["modifications"][:-MAX_MODIFICATIONS]
    etats = {"valider": "validée", "editer": "modifiée", "refuser": "refusée", "publier": "marquée comme publiée"}
    return {"resume": f"Idée {idee['id']} {etats[decision]}. C'est retenu pour les prochaines générations.",
            "idee": idee}


def lecons(donnees, produit):
    """Ce que les retours apprennent, pour la consigne du modèle et pour l'affichage."""
    memoire = donnees["memoire"].get(produit) or {"decisions": [], "modifications": []}
    decisions = memoire.get("decisions") or []
    motifs = collections.Counter(d["motif"].lower() for d in decisions if d.get("decision") == "refuser" and d.get("motif"))
    par_format = collections.defaultdict(lambda: {"valider": 0, "refuser": 0})
    for d in decisions:
        if d.get("decision") in ("valider", "refuser"):
            par_format[d.get("format", "?")][d["decision"]] += 1
    modifs = memoire.get("modifications") or []
    tendances = []
    if modifs:
        raccourci = sum(1 for m in modifs if m["longueur_apres"] < m["longueur_avant"] * 0.85)
        allonge = sum(1 for m in modifs if m["longueur_apres"] > m["longueur_avant"] * 1.15)
        moins_emojis = sum(1 for m in modifs if m["emojis_apres"] < m["emojis_avant"])
        moins_exclam = sum(1 for m in modifs if m["points_exclamation_apres"] < m["points_exclamation_avant"])
        moitie = len(modifs) / 2
        if raccourci > moitie:
            tendances.append("les textes sont souvent raccourcis : fais plus court")
        if allonge > moitie:
            tendances.append("les textes sont souvent allongés : développe davantage")
        if moins_emojis > moitie:
            tendances.append("les émojis sont souvent retirés : en mettre moins")
        if moins_exclam > moitie:
            tendances.append("les points d'exclamation sont souvent retirés : ton plus posé")
    return {
        "resume": (f"{len(decisions)} décision(s) retenue(s), {sum(motifs.values())} refus motivé(s), "
                   f"{len(modifs)} texte(s) modifié(s)."),
        "motifs_refus": [{"motif": m, "nombre": n} for m, n in motifs.most_common(10)],
        "par_format": {f: dict(v) for f, v in sorted(par_format.items())},
        "tendances": tendances,
        "exemples_modifies": [{"format": m["format"], "propose": m["propose"][:400], "modifie": m["modifie"][:400]}
                              for m in modifs[-3:]],
    }
