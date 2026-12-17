"""Variété des publications : règles contrôlées par le code, jamais seulement par la consigne du modèle.

Fonctions pures (aucune lecture, aucune écriture). Les valeurs viennent du profil produit (`variete`), jamais d'ici.
Une suite (`suite`) est la liste des publications du fil, par date : des idées, ou None pour un créneau encore vide.
Une idée sans critères (rangée avant leur ajout) compte comme un créneau vide pour les critères, mais ses textes
restent comparés.
"""
import re
import unicodedata

CRITERES = ("theme", "format", "angle", "style_visuel", "type_accroche")
TROP_RESSEMBLANT = "trop ressemblant"
MOTS_VIDES = frozenset("""a ai ainsi alors apres as au aucun aussi autre aux avec avant bien c ca car ce ces cet cette
chez ci comme d dans de des du elle en encore est et etes etre eu fait il ils j je jusqu l la le les leur leurs lors
lui m ma mais me meme mes mon n ne ni nos notre nous on ont ou par pas plus pour qu quand que quel quelle quels qui quoi
s sa sans se ses si son sont sous sur t ta te tes toi ton tous tout toute toutes tres tu un une va vers voici voila vos
votre vous y""".split())

NOMS_REGLES = {
    "consecutifs": "deux publications à la suite bien différentes",
    "themes": "assez de thèmes différents",
    "formats": "assez de formats différents",
    "styles": "assez de styles visuels différents",
    "sejours": "pas trop de séjours",
    "region": "région pas revenue trop tôt",
    "ville": "ville pas revenue trop tôt",
    "accroche": "accroche nouvelle",
    "structure": "structure de texte nouvelle",
    "appel_action": "appel à l'action nouveau",
    "proximite": "idée assez différente des dernières",
}


# --- Textes ----------------------------------------------------------------------------------------------------------

def sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", str(texte or "")) if not unicodedata.combining(c)).lower()


def mots(texte):
    """Mots utiles : minuscules, sans accents, émojis, ponctuation, hashtags ni mots vides."""
    brut = re.sub(r"#\w+", " ", sans_accents(texte).replace("œ", "oe"))
    return [m for m in re.findall(r"[a-z0-9]+", brut) if m not in MOTS_VIDES]


def part_commune(a, b):
    """Part des mots du plus court texte présents dans l'autre (0 à 1)."""
    a, b = set(a), set(b)
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def ressemblance(a, b):
    """Part de mots communs rapportée à la taille moyenne des deux textes (0 à 1) : un texte court n'est pas jugé
    proche d'un long seulement parce que ses mots s'y trouvent."""
    a, b = set(a), set(b)
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0


def accroche_reprise(a, b):
    a, b = mots(a), mots(b)
    if not a or not b:
        return False
    if a == b or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]):
        return True
    # moins de 3 mots utiles : une part commune n'a pas de sens, seule l'identité compte
    return min(len(set(a)), len(set(b))) >= 3 and part_commune(a, b) >= 0.6


def appel_repris(a, b):
    a, b = mots(a), mots(b)
    return bool(a and b) and (a == b or (min(len(set(a)), len(set(b))) >= 3 and part_commune(a, b) >= 0.7))


_PUCE = re.compile(r"^\s*(?:[-•*·–—]|\d{1,2}[.)]|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF])\s*")


def squelette(texte):
    """Forme du texte, bloc par bloc : Q (finit par « ? »), L<n> (liste de n lignes), C (court) ou P."""
    notes = []
    for bloc in re.split(r"\n\s*\n", str(texte or "").strip()):
        lignes = [l for l in bloc.splitlines() if l.strip()]
        if not lignes:
            continue
        puces = sum(1 for l in lignes if _PUCE.match(l))
        if puces >= 2 and puces >= len(lignes) - 1:
            notes.append(f"L{puces}")
        elif re.search(r"\?\W*$", bloc):
            notes.append("Q")
        else:
            notes.append("C" if len(bloc.strip()) <= 80 else "P")
    return "-".join(notes)


def forme(texte):
    """Le squelette d'un texte en toutes lettres, pour la consigne du modèle."""
    noms = {"Q": "question", "C": "phrase courte", "P": "paragraphe"}
    return " puis ".join(noms.get(n) or f"liste de {n[1:]}" for n in squelette(texte).split("-") if n) or "vide"


# --- Comparaisons ----------------------------------------------------------------------------------------------------

def a_criteres(idee):
    return bool(idee) and all(idee.get(c) for c in CRITERES)


def identiques(a, b):
    return [c for c in CRITERES if a.get(c) and a.get(c) == b.get(c)]


def _meme(a, b, champ):
    return bool(a.get(champ)) and sans_accents(a.get(champ)) == sans_accents(b.get(champ))


def seuil(regles, refus_ressemblants):
    return regles["seuil_resserre"] if refus_ressemblants >= regles["refus_pour_resserrer"] else regles["seuil_proximite"]


def trop_proche(a, b, limite):
    """Deux idées trop proches : 4 critères identiques, ou même ville et même thème, ou trop de mots communs."""
    if len(identiques(a, b)) >= 4 or (_meme(a, b, "destination") and _meme(a, b, "theme")):
        return True
    return ressemblance(mots(f"{a['accroche']} {a['texte']}"), mots(f"{b['accroche']} {b['texte']}")) >= limite


def reprises(idee, autres):
    """Règles de texte enfreintes par rapport à d'autres publications."""
    trouvees = []
    if any(accroche_reprise(idee["accroche"], o["accroche"]) for o in autres):
        trouvees.append("accroche")
    if any(squelette(idee["texte"]) == squelette(o["texte"]) for o in autres):
        trouvees.append("structure")
    if any(appel_repris(idee["appel_action"], o["appel_action"]) for o in autres):
        trouvees.append("appel_action")
    return trouvees


def _fenetres(longueur, i, taille):
    """Fenêtres de `taille` places qui contiennent i. Suite trop courte : une seule fenêtre, la suite entière."""
    if longueur <= taille:
        return [(0, longueur)]
    return [(d, d + taille) for d in range(max(0, i - taille + 1), min(i, longueur - taille) + 1)]


def _controler_fenetre(places, regles):
    connus = [p for p in places if a_criteres(p)]
    vides = regles["fenetre"] - len(connus)
    trouvees = []
    for regle, champ, mini in (("themes", "theme", "min_themes"), ("formats", "format", "min_formats"),
                               ("styles", "style_visuel", "min_styles")):
        if len({p[champ] for p in connus}) + vides < regles[mini]:
            trouvees.append(regle)
    if sum(1 for p in connus if p["theme"] in regles["themes_sejour"]) > regles["max_sejour"]:
        trouvees.append("sejours")
    return trouvees


def infractions(suite, i, regles, dates=None, refusees=(), refus_ressemblants=0):
    """Règles enfreintes par la publication placée en `i` (liste de clés de NOMS_REGLES, vide si tout va bien).
    `dates` : dates des places (datetime.date), pour l'écart entre deux passages dans la même ville."""
    idee = suite[i]
    if not idee:
        return []
    trouvees = []
    if a_criteres(idee):
        for j in (i - 1, i + 1):
            voisine = suite[j] if 0 <= j < len(suite) else None
            if a_criteres(voisine):
                memes = identiques(idee, voisine)
                if len(CRITERES) - len(memes) < regles["consecutifs_differents"] \
                        or any(c in memes for c in regles["consecutifs_obligatoires"]):
                    trouvees.append("consecutifs")
        for debut, fin in _fenetres(len(suite), i, regles["fenetre"]):
            trouvees += _controler_fenetre(suite[debut:fin], regles)
    autour = lambda n: [p for j, p in enumerate(suite) if p and j != i and abs(j - i) <= n]   # noqa: E731
    if any(_meme(idee, p, "region") for p in autour(regles["ecart_region"])):
        trouvees.append("region")
    if dates and any(p and j != i and _meme(idee, p, "destination")
                     and abs((dates[j] - dates[i]).days) < regles["ecart_ville_jours"] for j, p in enumerate(suite)):
        trouvees.append("ville")
    trouvees += reprises(idee, autour(regles["sans_reprise"]))
    limite = seuil(regles, refus_ressemblants)
    if any(trop_proche(idee, p, limite) for p in autour(regles["proximite"]) + list(refusees)
           if p.get("id") != idee.get("id")):
        trouvees.append("proximite")
    return list(dict.fromkeys(trouvees))


def bilan(suite, regles, dates=None, refusees=(), refus_ressemblants=0, depuis=0):
    """État de chaque règle sur les places à partir de `depuis` : respectée ou non, et à quelles places."""
    ou = {}
    for i in range(depuis, len(suite)):
        for r in infractions(suite, i, regles, dates, refusees, refus_ressemblants):
            ou.setdefault(r, []).append(i)
    return [{"regle": r, "libelle": nom, "respectee": r not in ou, "places": ou.get(r, [])}
            for r, nom in NOMS_REGLES.items()]


def libelles(regles_enfreintes):
    return ", ".join(NOMS_REGLES[r] for r in regles_enfreintes)


# --- Chiffres --------------------------------------------------------------------------------------------------------

_NOMBRES = {m: n for n, m in enumerate("""deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze
quinze seize""".split(), 2)}
_NOMBRES.update({"vingt": 20, "cent": 100, "cents": 100, "mille": 1000})


def nombres(texte):
    """Nombres d'un texte, en chiffres ou en lettres. Le numéro en tête d'une ligne de liste n'en est pas un."""
    trouves = set()
    for ligne in sans_accents(texte).splitlines():
        ligne = re.sub(r"^\s*\d{1,2}[.)]\s+", "", ligne)
        ligne = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", "", ligne)
        trouves |= {m.replace(",", ".") for m in re.findall(r"\d+(?:[.,]\d+)?", ligne)}
        texte_composes = re.sub(r"\bdix[- ](sept|huit|neuf)\b",
                                lambda m: " " + str(10 + _NOMBRES[m.group(1)]) + " ", ligne)
        if texte_composes != ligne:
            trouves |= set(re.findall(r"\b1[789]\b", texte_composes))
        trouves |= {str(_NOMBRES[m]) for m in re.findall(r"[a-z]+", texte_composes) if m in _NOMBRES}
    return trouves


# --- Lecture du profil -----------------------------------------------------------------------------------------------

def captures_disponibles(profil):
    return {c["cle"]: c["ecran"] for c in profil.get("captures") or [] if c.get("disponible") is True}


def themes_possibles(profil):
    """Thèmes que le modèle peut proposer : ni réservés, ni dépendants de captures qui manquent encore."""
    captures = captures_disponibles(profil)
    return {c: t for c, t in (profil.get("criteres") or {}).get("theme", {}).items()
            if not t.get("reserve") and (captures or not t.get("captures"))}


def region(profil, ville):
    """(ville, région) du profil pour un nom de ville, sans tenir compte des accents ; None si elle n'y est pas."""
    for liste in profil["villes"].values():
        for v in liste:
            if sans_accents(v["ville"]) == sans_accents(str(ville).strip()):
                return v["ville"], v["region"]
    return None
