"""Calendrier éditorial : fréquence par produit (3 publications par semaine par défaut) et planning de la semaine.

`preparer_planning` propose le planning de la semaine suivante sans rien écrire ; `planifier` l'enregistre.
Le planning ne publie rien : il place des idées (validées d'abord, puis brouillons à valider) sur des créneaux.

Profil avec `criteres` : chaque créneau du fil porte deux idées conformes aux règles de variété (`variete.py`), la
première retenue par défaut ; `planifier(produit, prochaines=9)` complète les 9 prochains créneaux et les stories de
la semaine suivante, `choisir` change l'idée retenue, `inscrire_etablissement` place un séjour demandé. Un créneau
qu'aucune idée conforme ne peut remplir reste vide. Un choix déjà fait n'est jamais remplacé.
"""
import datetime
import itertools
import re
import uuid

from agent_communication import catalogue as profils
from agent_communication import stockage, variete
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


# --- Profil avec critères : places du fil, règles de variété, deux idées par créneau -----------------------------------

PROCHAINES = 9
HEURE_STORY = "18:00"
JOURS_OFFICE = 2            # première idée retenue d'office deux jours avant la publication
INSCRIPTION_JOURS = (14, 28)


def _est_story(entree):
    return entree.get("format") == "story"


def _date(entree):
    return datetime.date.fromisoformat(entree["date"])


def _semaine_de(jour):
    annee, numero, _ = jour.isocalendar()
    return f"{annee}-W{numero:02d}"


def _entree(date, heure, **kw):
    return {"date": date.isoformat(), "jour": JOURS[date.weekday()], "heure": heure, "id": "", "statut": "",
            "format": "", "accroche": "", "choix": [], "choisi": "", **kw}


def _decrire(entree, idee):
    """Recopie dans la place ce que l'agent chef affiche de l'idée retenue."""
    entree.update({"id": idee["id"] if idee else "", "statut": idee["statut"] if idee else "",
                   "format": idee["format"] if idee else "", "accroche": idee["accroche"] if idee else ""})


class _Fil:
    """Publications du fil d'un produit, par date, avec leurs règles. Travaille sur `donnees`, sans rien écrire."""

    def __init__(self, donnees, profil):
        self.donnees, self.profil, self.regles = donnees, profil, profil["variete"]
        self.calendrier = donnees["calendrier"].setdefault(profil["cle"], {})
        jour = aujourdhui()
        refus = [i for i in donnees["idees"].values()
                 if i["produit"] == profil["cle"] and i["statut"] == "rejected"
                 and i.get("motif_refus", "").strip().lower() == variete.TROP_RESSEMBLANT
                 and (jour - datetime.date.fromisoformat(i["modifie_le"][:10])).days <= 30]
        self.refusees, self.nb_refus = refus, len(refus)

    def idee(self, entree):
        i = self.donnees["idees"].get(entree.get("id") or "")
        return i if i and i["statut"] != "rejected" else None

    def places(self):
        toutes = [e for plan in self.calendrier.values() for e in plan if not _est_story(e)]
        return sorted(toutes, key=lambda e: (e["date"], e["heure"]))

    def suite(self, places):
        return [self.idee(e) for e in places]

    def infractions(self, places, entree, idee):
        """Règles enfreintes si `idee` prenait la place `entree`."""
        i = next(n for n, e in enumerate(places) if e is entree)
        suite = self.suite(places)
        suite[i] = idee
        return variete.infractions(suite, i, self.regles, [_date(e) for e in places], self.refusees, self.nb_refus)

    def prises(self):
        return {x for plan in self.calendrier.values() for e in plan for x in [e.get("id"), *(e.get("choix") or [])] if x}

    def reserve(self, stories=False):
        """Idées libres : validées d'abord, puis brouillons, des plus anciennes aux plus récentes."""
        prises = self.prises()
        libres = [i for i in self.donnees["idees"].values()
                  if i["produit"] == self.profil["cle"] and i["statut"] in ("approved", "draft")
                  and i["id"] not in prises and (i["format"] == "story") == stories
                  and (stories or variete.a_criteres(i))]
        return sorted(libres, key=lambda i: (i["statut"] != "approved", i["cree_le"]))

    def ouvrir(self, n, depuis):
        """Ajoute au calendrier les créneaux manquants pour que les n prochains du fil existent. Les renvoie."""
        frequence_hebdo = frequence(self.donnees, self.profil)
        lundi = depuis - datetime.timedelta(days=depuis.weekday())
        for _ in range(60):
            avenir = [e for e in self.places() if _date(e) >= depuis]
            if len(avenir) >= n and _date(avenir[n - 1]) < lundi:
                return avenir[:n]
            self.ouvrir_semaine(lundi, frequence_hebdo, depuis)
            lundi += datetime.timedelta(days=7)
        return [e for e in self.places() if _date(e) >= depuis][:n]

    def ouvrir_semaine(self, lundi, par_semaine, depuis=None):
        plan = self.calendrier.setdefault(_semaine_de(lundi), [])
        fil = [e for e in plan if not _est_story(e)]
        for c in _creneaux(self.profil, par_semaine):
            date = lundi + datetime.timedelta(days=JOURS.index(c["jour"]))
            if len(fil) >= par_semaine or (depuis and date < depuis) \
                    or any(e["date"] == date.isoformat() and (par_semaine <= 7 or e["heure"] == c["heure"]) for e in fil):
                continue
            entree = _entree(date, c["heure"])
            plan.append(entree)
            fil.append(entree)
        plan.sort(key=lambda e: (e["date"], e["heure"]))

    @staticmethod
    def _garde(idee):
        return bool(idee) and (idee["statut"] in ("approved", "published")
                               or (idee["statut"] == "draft" and variete.a_criteres(idee)))

    def remplir(self, entrees):
        """Donne à chaque créneau une idée conforme, puis une seconde au choix. Ce qui est en place ne bouge pas."""
        for rang in (1, 2):
            for e in entrees:
                e.setdefault("choix", [e["id"]] if e.get("id") else [])
                e.setdefault("choisi", "")
                if e["choisi"] or e.get("etablissement"):
                    continue
                # un brouillon d'avant les critères, jamais validé, cède sa place à une idée variée
                e["choix"] = [x for x in e["choix"] if self._garde(self.donnees["idees"].get(x))]
                places = self.places()
                if rang == 2:   # une seconde idée que les publications voisines ont rendue impossible est rendue
                    e["choix"] = e["choix"][:1] + [x for x in e["choix"][1:]
                                                   if not self.infractions(places, e, self.donnees["idees"][x])]
                if rang == 1 and e["choix"] and e["id"] != e["choix"][0]:   # l'idée retenue a été retirée
                    seconde = self.donnees["idees"][e["choix"][0]]
                    if self.infractions(places, e, seconde):
                        e["choix"] = []
                    else:
                        _decrire(e, seconde)
                if len(e["choix"]) >= rang:
                    continue
                conformes = [i for i in self.reserve() if not self.infractions(places, e, i)]
                if rang == 2 and e["choix"]:   # la seconde idée offre un vrai choix : un autre thème si possible
                    theme = self.donnees["idees"][e["choix"][0]].get("theme")
                    conformes.sort(key=lambda i: i["theme"] == theme)
                else:
                    conformes.sort(key=lambda i: i["creneau"]["jour"] != e["jour"])
                if conformes:
                    e["choix"].append(conformes[0]["id"])
                if rang == 1:
                    _decrire(e, conformes[0] if conformes else None)

    def stories(self, lundi):
        """Stories de la semaine, les jours sans publication : ni accroche ni appel à l'action des 10 dernières."""
        plan = self.calendrier.setdefault(_semaine_de(lundi), [])
        voulues = self.profil.get("stories_hebdo", 0) - sum(1 for e in plan if _est_story(e))
        occupes = {e["date"] for e in plan}
        jours = [lundi + datetime.timedelta(days=n) for n in range(7)]
        libres = [j for j in jours if j.isoformat() not in occupes]
        # réparties dans la semaine plutôt que groupées en début
        pas = len(libres) / voulues if voulues > 0 else 0
        for j in (dict.fromkeys(libres[int(k * pas)] for k in range(min(voulues, len(libres)))) if pas else ()):
            dernieres = sorted((e for p in self.calendrier.values() for e in p if _est_story(e)),
                               key=lambda e: (e["date"], e["heure"]))[-self.regles["sans_reprise"]:]
            dernieres = [i for i in map(self.idee, dernieres) if i]
            for i in self.reserve(stories=True):
                if not {"accroche", "appel_action"} & set(variete.reprises(i, dernieres)):
                    entree = _entree(j, HEURE_STORY, choix=[i["id"]])
                    _decrire(entree, i)
                    plan.append(entree)
                    break
        plan.sort(key=lambda e: (e["date"], e["heure"]))


class Recentes:
    """Ce à quoi une idée nouvelle est comparée dès sa génération : dernières publications servies ou planifiées,
    idées encore en réserve et refus « trop ressemblant ». Les autres règles dépendent du créneau."""

    def __init__(self, donnees, profil):
        fil = _Fil(donnees, profil)
        self.regles, self.refusees, self.nb_refus = fil.regles, fil.refusees, fil.nb_refus
        self.publications = [i for i in fil.suite(fil.places()) if i][-self.regles["proximite"]:]
        self.reserve = fil.reserve() + fil.reserve(stories=True)

    def infractions(self, idee, lot):
        limite = variete.seuil(self.regles, self.nb_refus)
        trouvees = variete.reprises(idee, self.publications[-self.regles["sans_reprise"]:]) \
            if idee["format"] != "story" else []
        if any(variete.trop_proche(idee, o, limite) for o in self.publications + self.reserve + self.refusees + lot):
            trouvees.append("proximite")
        return trouvees


def liberer(donnees, profil, id_idee):
    """Idée refusée : retirée de son créneau, que la seconde idée prend si elle respecte les règles."""
    if not profil.get("criteres"):
        return
    fil = _Fil(donnees, profil)
    for plan in fil.calendrier.values():
        for e in plan:
            if id_idee not in (e.get("choix") or []) and e.get("id") != id_idee:
                continue
            e["choix"] = [x for x in e.get("choix") or [] if x != id_idee]
            if e.get("id") == id_idee:
                story = _est_story(e)
                e["id"], e["choisi"], e["etablissement"] = "", "", False
                suivante = donnees["idees"].get(e["choix"][0]) if e["choix"] else None
                if suivante and not story and fil.infractions(fil.places(), e, suivante):
                    suivante, e["choix"] = None, []
                _decrire(e, suivante)
                if story and not suivante:
                    plan.remove(e)
            return


def _completer(donnees, profil, prochaines):
    fil = _Fil(donnees, profil)
    demain = aujourdhui() + datetime.timedelta(days=1)
    places = fil.ouvrir(prochaines, demain)
    fil.remplir(places)
    fil.stories(_lundi(semaine_suivante()))
    return places


def _semaine_variee(donnees, profil, semaine):
    fil = _Fil(donnees, profil)
    lundi = _lundi(semaine)
    fil.ouvrir_semaine(lundi, frequence(donnees, profil))
    places = [e for e in fil.calendrier[_semaine_de(lundi)] if not _est_story(e)]
    fil.remplir(places)
    return places


def _prochaines(valeur):
    if not isinstance(valeur, int) or isinstance(valeur, bool) or not 1 <= valeur <= 30:
        raise ErreurCommunication("Nombre de prochaines publications attendu : de 1 à 30.")
    return valeur


def _planning(donnees, profil, semaine, prochaines):
    """(phrase, semaine, places) ; modifie `donnees` pour un profil avec critères."""
    if prochaines is not None and not profil.get("criteres"):
        raise ErreurCommunication(f"{profil['nom']} n'a pas de critères de variété : planifie semaine par semaine.")
    if prochaines is not None:
        plan = _completer(donnees, profil, _prochaines(prochaines))
        titre = f"{len(plan)} prochaines publications"
        semaine = _semaine_de(_date(plan[0])) if plan else semaine_suivante()
    elif profil.get("criteres"):
        plan, titre = _semaine_variee(donnees, profil, semaine), f"semaine {semaine}"
    else:
        plan, titre = _proposer(donnees, profil, semaine), None
    if titre is None:
        return _texte_plan(profil, semaine, plan), semaine, plan
    vides = [e for e in plan if not e["id"]]
    seules = sum(1 for e in plan if e["id"] and len(e["choix"]) < 2 and not e["choisi"])
    resume = f"Planning {profil['nom']}, {titre} : {len(plan) - len(vides)} créneau(x) rempli(s) sur {len(plan)}."
    if seules:
        resume += f" {seules} n'ont qu'une idée conforme."
    if vides:
        resume += (" Sans idée conforme aux règles de variété : " + ", ".join(f"{e['jour']} {e['date']}" for e in vides)
                   + ". Lance une génération.")
    return resume, semaine, plan


def preparer_planning(produit, semaine=None, prochaines=None):
    """Propose le planning d'une semaine (par défaut la suivante), ou des `prochaines` publications, sans rien écrire."""
    profil = profils.charger(produit)
    semaine = semaine or semaine_suivante()
    donnees = stockage.lire()
    existe = semaine in (donnees["calendrier"].get(profil["cle"]) or {})
    resume, semaine, plan = _planning(donnees, profil, semaine, prochaines)
    if existe and not profil.get("criteres"):
        resume += " Elle a déjà un planning : il sera remplacé."
    return {"resume": resume, "produit": profil["cle"], "semaine": semaine, "planning": plan}


def planifier(produit, semaine=None, prochaines=None):
    """Enregistre le planning proposé (après confirmation). Sans critères, un planning existant pour cette semaine est
    remplacé ; avec critères, il est complété, et les idées déjà placées restent."""
    profil = profils.charger(produit)
    semaine = semaine or semaine_suivante()
    with stockage.modification() as donnees:
        resume, semaine, plan = _planning(donnees, profil, semaine, prochaines)
        if not profil.get("criteres"):
            donnees["calendrier"].setdefault(profil["cle"], {})[semaine] = plan
    return {"resume": "Enregistré. " + resume, "produit": profil["cle"], "semaine": semaine, "planning": plan}


def _profil_varie(produit):
    profil = profils.charger(produit)
    if not profil.get("criteres"):
        raise ErreurCommunication(f"{profil['nom']} n'a pas de critères de variété.")
    return profil


def apercu(produit, prochaines=PROCHAINES):
    """Prochains créneaux, leurs deux idées et l'état des règles de variété (lecture seule)."""
    profil = _profil_varie(produit)
    donnees = stockage.lire()
    fil = _Fil(donnees, profil)
    demain = aujourdhui() + datetime.timedelta(days=1)
    places = fil.places()
    avenir = [n for n, e in enumerate(places) if _date(e) >= demain][:_prochaines(prochaines)]
    creneaux = []
    for n in avenir:
        e = places[n]
        choix = [donnees["idees"][x] for x in e.get("choix") or ([e["id"]] if e["id"] else []) if x in donnees["idees"]]
        creneaux.append({"date": e["date"], "jour": e["jour"], "heure": e["heure"], "id": e["id"],
                         "choisi": e.get("choisi", ""), "idees": choix,
                         "possibles": [i["id"] for i in choix if not fil.infractions(places, e, i)]})
    fin = avenir[-1] + 1 if avenir else 0
    regles = variete.bilan(fil.suite(places[:fin]), fil.regles, [_date(e) for e in places[:fin]], fil.refusees,
                           fil.nb_refus, depuis=avenir[0]) if avenir else []
    for regle in regles:
        regle["ou"] = [f"{places[n]['jour']} {places[n]['date']}" for n in regle.pop("places")]
    limite = (aujourdhui() + datetime.timedelta(days=JOURS_OFFICE)).isoformat()
    a_retenir = [{"date": c["date"], "heure": c["heure"], "id": c["id"]} for c in creneaux
                 if c["id"] and not c["choisi"] and c["date"] <= limite]
    remplis = sum(1 for c in creneaux if c["id"])
    non_tenues = [x["libelle"] for x in regles if not x["respectee"]]
    resume = (f"{profil['nom']} : {remplis} des {len(creneaux)} prochaines publications ont une idée. "
              if creneaux else f"{profil['nom']} : aucune publication planifiée.")
    if creneaux:
        resume += ("Règles de variété non respectées : " + ", ".join(non_tenues) + "." if non_tenues
                   else "Toutes les règles de variété sont respectées.")
    semaine = semaine_suivante()
    stories = {"semaine": semaine, "voulues": profil.get("stories_hebdo", 0),
               "prevues": sum(1 for e in fil.calendrier.get(semaine) or [] if _est_story(e))}
    return {"resume": resume, "produit": profil["cle"], "creneaux": creneaux, "regles": regles, "a_retenir": a_retenir,
            "stories": stories}


def _verifier_choix(donnees, profil, date, heure, id_idee):
    fil = _Fil(donnees, profil)
    places = fil.places()
    entree = next((e for e in places if e["date"] == str(date) and e["heure"] == str(heure)), None)
    if not entree:
        raise ErreurCommunication("Aucune publication planifiée à cette date et à cette heure.")
    if str(id_idee) not in (entree.get("choix") or []):
        raise ErreurCommunication("Cette idée n'est pas proposée pour ce créneau.")
    idee = donnees["idees"].get(str(id_idee))
    if not idee or idee["statut"] not in ("approved", "draft"):
        raise ErreurCommunication("Cette idée n'est plus disponible.")
    enfreintes = fil.infractions(places, entree, idee)
    if enfreintes:
        raise ErreurCommunication("Ce choix casse une règle de variété avec les publications voisines : "
                                  + variete.libelles(enfreintes) + ".")
    return entree, idee


def preparer_choix(produit, date, heure, id_idee):
    """Vérifie le choix d'une idée pour un créneau, sans rien écrire."""
    profil = _profil_varie(produit)
    entree, idee = _verifier_choix(stockage.lire(), profil, date, heure, id_idee)
    return {"resume": f"Je vais retenir « {idee['accroche']} » pour le {entree['jour']} {entree['date']} à "
                      f"{entree['heure']}. L'autre idée revient en réserve. Rien n'est publié.",
            "produit": profil["cle"], "date": entree["date"], "heure": entree["heure"], "id": idee["id"]}


def choisir(produit, date, heure, id_idee, office=False):
    """Retient une idée pour un créneau ; l'autre revient en réserve, sans compter comme un refus. `office` : choix
    fait d'office par l'agent chef deux jours avant la publication (noté comme tel)."""
    profil = _profil_varie(produit)
    with stockage.modification() as donnees:
        entree, idee = _verifier_choix(donnees, profil, date, heure, id_idee)
        if office and entree.get("choisi"):
            raise ErreurCommunication("Une idée a déjà été choisie pour ce créneau.")
        entree["choix"], entree["choisi"] = [idee["id"]], "office" if office else "utilisatrice"
        _decrire(entree, idee)
    return {"resume": f"« {idee['accroche']} » est retenue pour le {entree['jour']} {entree['date']} à "
                      f"{entree['heure']}" + (" (choix d'office)." if office else "."),
            "produit": profil["cle"], "date": entree["date"], "heure": entree["heure"], "id": idee["id"]}


# --- Séjour demandé par un établissement ------------------------------------------------------------------------------

_BROUILLON = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
# Textes de départ : le nom et la commune viennent d'un tiers, ce sont des données ; l'agent Instagram complète avec
# le séjour réel.
_TEXTES_ETABLISSEMENT = (
    ("scene", "recit", "Poser ses valises chez {nom}, à {commune}",
     "{nom} nous a proposé de faire étape à {commune}.\n\nLe séjour s'est construit autour de cette adresse.",
     "Composez un séjour autour de votre adresse préférée."),
    ("lieu_nomme", "journee_type", "{nom} : notre étape à {commune}",
     "Où s'arrêter à {commune} ?\n\nChez {nom}, qui nous a écrit pour figurer dans un séjour.\n\nLe programme du "
     "jour suit, avec ses autres étapes.",
     "Enregistrez cette étape pour votre passage dans la région."),
    ("question", "question_reponse", "Vous passez par {commune} ?",
     "Vous cherchez une étape à {commune} ?",
     "Dites-nous en commentaire quelle adresse vous aimeriez voir."),
    ("conseil", "fiche_pratique", "Gardez {commune} pour une halte, avec {nom}",
     "Une adresse à connaître : {nom}.\n\nElle se trouve à {commune}, et le séjour passe par elle.\n\n"
     "Le détail des étapes est dans la publication.",
     "Partagez ce parcours à la personne qui vous accompagnera."),
)


def _donnee(valeur, nom):
    v = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f{}<>]", " ", str(valeur or ""))).strip()
    if not v or len(v) > 120:
        raise ErreurCommunication(f"{nom} attendu, en 120 caractères au plus.")
    return v


def _idee_etablissement(profil, nom, commune, brouillon, modele, fmt, angle, style):
    accroche_type, structure, accroche, texte, appel = modele
    valeurs = {"nom": nom, "commune": commune}
    connue = variete.region(profil, commune)
    maintenant = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    texte = texte.format(**valeurs)
    return {"objectif": "engagement", "cible": "voyageurs de passage dans la région", "format": fmt,
            "accroche": accroche.format(**valeurs)[:200], "texte": texte, "hashtags": list(profil["hashtags_base"]),
            "appel_action": appel, "destination": connue[0] if connue else commune,
            "region": connue[1] if connue else "", "slides": [], "plans": [], "ambiance_musicale": "",
            "visuel": {"type": "image_generee", "description": "Séjour préparé par l'agent Instagram",
                       "prompt_image": "", "captures": []},
            "creneau": {"jour": "samedi", "heure": "10:00", "raison": ""}, "reseaux": ["instagram"],
            "fonctionnalites": [], "theme": "etablissement", "angle": angle, "style_visuel": style,
            "type_accroche": accroche_type, "structure": structure, "article": "",
            "etablissement": {"nom": nom, "commune": commune, "brouillon": brouillon},
            "id": uuid.uuid4().hex[:12], "produit": profil["cle"], "statut": "draft", "motif_refus": "",
            "texte_propose": texte, "cree_le": maintenant, "modifie_le": maintenant}


def _inscription(donnees, profil, nom, commune, brouillon):
    nom, commune = _donnee(nom, "Nom de l'établissement"), _donnee(commune, "Commune de l'établissement")
    brouillon = str(brouillon or "").strip().lower()
    if "etablissement" not in profil["criteres"]["theme"]:
        raise ErreurCommunication(f"{profil['nom']} n'accepte pas de séjour demandé par un établissement.")
    if not _BROUILLON.fullmatch(brouillon):
        raise ErreurCommunication("Identifiant du brouillon invalide.")
    cle = lambda e: (variete.sans_accents(e["nom"]), variete.sans_accents(e["commune"]))   # noqa: E731
    for i in donnees["idees"].values():
        e = i.get("etablissement")
        if e and i["produit"] == profil["cle"] and (e["brouillon"] == brouillon or (
                i["statut"] in ("draft", "approved") and cle(e) == cle({"nom": nom, "commune": commune}))):
            raise ErreurCommunication("Ce séjour est déjà inscrit au calendrier.")
    fil = _Fil(donnees, profil)
    jour = aujourdhui()
    styles = {s: v["formats"] for s, v in profil["criteres"]["style_visuel"].items() if v.get("exige") != "captures"}
    angles = [a for a in ("itineraire", "decouverte", "inspiration", "pratique") if a in profil["criteres"]["angle"]]
    for limite in INSCRIPTION_JOURS:
        fin = jour + datetime.timedelta(days=limite)
        lundi = jour - datetime.timedelta(days=jour.weekday())
        while lundi <= fin:
            fil.ouvrir_semaine(lundi, frequence(donnees, profil), jour + datetime.timedelta(days=1))
            lundi += datetime.timedelta(days=7)
        places = fil.places()
        for e in places:
            if e["id"] or not jour < _date(e) <= fin:   # rien n'est remplacé
                continue
            for modele, style, angle in itertools.product(_TEXTES_ETABLISSEMENT, styles, angles):
                if "carrousel" not in styles[style]:
                    continue
                idee = _idee_etablissement(profil, nom, commune, brouillon, modele, "carrousel", angle, style)
                if not fil.infractions(places, e, idee):
                    return e, idee, limite
    raise ErreurCommunication(f"Aucun créneau libre conforme aux règles de variété dans les {INSCRIPTION_JOURS[-1]} "
                              "prochains jours : rien n'a été inscrit.")


def _texte_inscription(e, limite, verbe):
    retard = "" if limite == INSCRIPTION_JOURS[0] else f" (aucun créneau conforme dans les {INSCRIPTION_JOURS[0]} jours)"
    return (f"{verbe} le séjour de cet établissement au {e['jour']} {e['date']} à {e['heure']}{retard}. Sa publication "
            "reste soumise à ton « Approuver » chez l'agent Instagram.")


def preparer_inscription(produit, nom, commune, brouillon):
    """Cherche le créneau d'un séjour demandé par un établissement, sans rien écrire."""
    profil = _profil_varie(produit)
    e, _, limite = _inscription(stockage.lire(), profil, nom, commune, brouillon)
    return {"resume": _texte_inscription(e, limite, "Je vais inscrire"), "produit": profil["cle"], "date": e["date"],
            "heure": e["heure"]}


def inscrire_etablissement(produit, nom, commune, brouillon):
    """Inscrit au calendrier le séjour demandé par un établissement : premier créneau libre et conforme."""
    profil = _profil_varie(produit)
    with stockage.modification() as donnees:
        e, idee, limite = _inscription(donnees, profil, nom, commune, brouillon)
        donnees["idees"][idee["id"]] = idee
        e.update({"choix": [idee["id"]], "choisi": "etablissement", "etablissement": True})
        _decrire(e, idee)
    return {"resume": _texte_inscription(e, limite, "J'ai inscrit"), "produit": profil["cle"], "date": e["date"],
            "heure": e["heure"], "id": idee["id"]}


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
