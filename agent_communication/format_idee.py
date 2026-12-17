"""Idée de contenu : format JSON strict servi à l'interface, et sa vérification.

Une réponse du modèle n'est jamais rangée telle quelle : chaque idée est reconstruite champ par champ à partir du
schéma ci-dessous (champs inconnus ignorés, textes bornés, valeurs hors liste refusées).
"""
import datetime
import re
import uuid

from agent_communication import variete

OBJECTIFS = ("notoriete", "telechargement", "engagement")
STATUTS = ("draft", "approved", "rejected", "published")
FORMATS_POST = ("post_image", "carrousel")
FORMATS_VIDEO = ("reel", "story")
FORMATS_VISUEL = ("capture_mise_en_scene", "avant_apres", "infographie", "mini_tuto")
FORMATS = FORMATS_POST + FORMATS_VIDEO + FORMATS_VISUEL
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
TYPES_VISUEL = ("image_generee", "captures")
RESEAUX = ("instagram", "facebook")

MAX = {"court": 200, "moyen": 600, "long": 2200}
SCHEMA = {
    "id": "identifiant attribué par l'agent",
    "produit": "clé du profil produit",
    "objectif": "|".join(OBJECTIFS),
    "cible": "public visé, en une phrase",
    "format": "|".join(FORMATS),
    "reseaux": ["instagram", "facebook"],
    "accroche": "première ligne qui arrête le défilement",
    "texte": "légende complète, prête à publier (sans les hashtags)",
    "hashtags": ["#exemple"],
    "appel_action": "appel à l'action",
    "fonctionnalites": ["clés des fonctionnalités vérifiées mises en avant"],
    "destination": "destination française de saison mise en scène, ou chaîne vide",
    "slides": [{"numero": 1, "titre": "titre de la slide", "texte": "texte détaillé de la slide"}],
    "plans": [{"numero": 1, "duree_s": 3, "ecran": "ce qu'on voit à l'écran", "surimpression": "texte en surimpression",
               "voix_off": "voix off"}],
    "ambiance_musicale": "ambiance musicale (réel et story)",
    "visuel": {"type": "|".join(TYPES_VISUEL), "description": "description précise de ce qu'il faut produire",
               "prompt_image": "prompt prêt à coller dans un générateur d'images (type image_generee)",
               "captures": [{"ecran": "quel écran", "etat": "dans quel état", "recadrage": "quel recadrage"}]},
    "creneau": {"jour": "|".join(JOURS), "heure": "HH:MM", "raison": "pourquoi ce créneau"},
    "theme": "thème, parmi ceux du profil (profil avec critères)", "angle": "angle, parmi ceux du profil",
    "style_visuel": "gabarit visuel, parmi ceux du profil", "type_accroche": "type d'accroche, parmi ceux du profil",
    "structure": "plan du texte, parmi ceux du profil", "region": "région de la destination, donnée par le profil",
    "article": "titre de l'article de Wikipédia qui sert de source, ou chaîne vide",
    "etablissement": {"nom": "établissement qui a demandé le séjour", "commune": "", "brouillon": ""},
    "statut": "|".join(STATUTS),
    "motif_refus": "motif court, obligatoire en cas de refus",
    "cree_le": "date ISO", "modifie_le": "date ISO",
}


class IdeeInvalide(ValueError):
    """Raison courte, sans recopier le contenu reçu."""


def _texte(v, maxi, obligatoire=True, nom="texte"):
    if v is None:
        v = ""
    if not isinstance(v, (str, int, float)) or isinstance(v, bool):
        raise IdeeInvalide(f"{nom} : texte attendu")
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(v)).strip()
    if obligatoire and not v:
        raise IdeeInvalide(f"{nom} manquant")
    if len(v) > maxi:
        raise IdeeInvalide(f"{nom} trop long")
    return v


def _choix(v, valeurs, nom):
    v = str(v or "").strip().lower()
    if v not in valeurs:
        raise IdeeInvalide(f"{nom} hors liste")
    return v


def _liste(v, nom, maxi):
    if v is None:
        return []
    if not isinstance(v, list):
        raise IdeeInvalide(f"{nom} : liste attendue")
    if len(v) > maxi:
        raise IdeeInvalide(f"{nom} : trop d'éléments")
    return v


def _hashtags(v):
    tags = []
    for h in _liste(v, "hashtags", 30):
        h = _texte(h, 60, nom="hashtag").replace(" ", "")
        h = h if h.startswith("#") else "#" + h
        if not re.fullmatch(r"#[\w]{2,59}", h):
            raise IdeeInvalide("hashtag invalide")
        if h.lower() not in (t.lower() for t in tags):
            tags.append(h)
    return tags


def _creneau(v):
    if not isinstance(v, dict):
        raise IdeeInvalide("creneau manquant")
    heure = str(v.get("heure") or "").strip()
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", heure):
        raise IdeeInvalide("creneau : heure HH:MM attendue")
    return {"jour": _choix(v.get("jour"), JOURS, "creneau.jour"), "heure": heure,
            "raison": _texte(v.get("raison"), MAX["court"], obligatoire=False, nom="creneau.raison")}


def _visuel(v, fmt):
    if not isinstance(v, dict):
        raise IdeeInvalide("visuel manquant")
    sorte = _choix(v.get("type"), TYPES_VISUEL, "visuel.type")
    visuel = {"type": sorte, "description": _texte(v.get("description"), MAX["moyen"], nom="visuel.description"),
              "prompt_image": "", "captures": []}
    if sorte == "image_generee":
        visuel["prompt_image"] = _texte(v.get("prompt_image"), 1500, nom="visuel.prompt_image")
    else:
        for c in _liste(v.get("captures"), "visuel.captures", 12):
            if not isinstance(c, dict):
                raise IdeeInvalide("capture invalide")
            visuel["captures"].append({k: _texte(c.get(k), MAX["court"], nom=f"capture.{k}")
                                       for k in ("ecran", "etat", "recadrage")})
        if not visuel["captures"]:
            raise IdeeInvalide("visuel.captures vide")
    if fmt in ("capture_mise_en_scene", "mini_tuto") and sorte != "captures":
        raise IdeeInvalide("ce format demande des captures d'écran")
    return visuel


def _cles_captures(visuel, disponibles):
    """Avec des critères, « ecran » d'une capture est une clé de capture disponible du profil."""
    if any(c["ecran"] not in disponibles for c in visuel["captures"]):
        raise IdeeInvalide("capture indisponible")


def _ajouter_criteres(idee, brute, profil):
    """Critères de variété, vérifiés contre les listes fermées du profil. Modifie `idee`."""
    criteres, fmt = profil["criteres"], idee["format"]
    themes = variete.themes_possibles(profil)
    captures = variete.captures_disponibles(profil)
    for c in ("theme", "angle", "style_visuel", "type_accroche", "structure"):
        idee[c] = _choix(brute.get(c), themes if c == "theme" else criteres[c], c)
    theme, style = themes[idee["theme"]], criteres["style_visuel"][idee["style_visuel"]]
    if theme.get("formats") and fmt not in theme["formats"]:
        raise IdeeInvalide("format impossible pour ce thème")
    if fmt not in style["formats"]:
        raise IdeeInvalide("style visuel impossible pour ce format")
    idee["region"] = ""
    if idee["destination"]:
        connue = variete.region(profil, idee["destination"])
        if not connue:
            raise IdeeInvalide("destination hors de la liste du profil")
        idee["destination"], idee["region"] = connue
    elif theme.get("destination") or style.get("exige") == "destination":
        raise IdeeInvalide("destination obligatoire pour ce thème ou ce style")
    if style.get("exige") == "captures" and idee["visuel"]["type"] != "captures":
        raise IdeeInvalide("style visuel sans capture")
    _cles_captures(idee["visuel"], captures)
    idee["article"] = _texte(brute.get("article"), 150, obligatoire=bool(theme.get("article")), nom="article")
    # Aucun chiffre inventé : seuls ceux du profil sont admis (l'agent Instagram ajoute ceux des données réelles)
    admis = variete.nombres(" ".join([profil["description"], profil["appel_action"]]
                                     + [f"{f['libelle']} {f['description']}" for f in profil["fonctionnalites"]]))
    publies = [idee["accroche"], idee["texte"], idee["appel_action"], " ".join(idee["hashtags"])]
    publies += [x for s in idee["slides"] for x in (s["titre"], s["texte"])]
    publies += [x for p in idee["plans"] for x in (p["surimpression"], p["voix_off"])]
    if variete.nombres("\n".join(publies)) - admis:
        raise IdeeInvalide("chiffre absent du profil")


def normaliser(brute, produit, fonctionnalites_verifiees, profil=None):
    """Reconstruit une idée proposée par le modèle. `fonctionnalites_verifiees` : clés des fonctionnalités dont la
    présence a été vérifiée dans le dépôt ; une idée qui en cite une autre est refusée (IdeeInvalide). `profil` : avec
    des `criteres`, l'idée doit aussi porter les siens et ne citer aucun chiffre absent du profil."""
    avec_criteres = bool(profil and profil.get("criteres"))
    if not isinstance(brute, dict):
        raise IdeeInvalide("idée : objet attendu")
    fmt = _choix(brute.get("format"), FORMATS, "format")
    idee = {
        "objectif": _choix(brute.get("objectif"), OBJECTIFS, "objectif"),
        "cible": _texte(brute.get("cible"), MAX["court"], nom="cible"),
        "format": fmt,
        "accroche": _texte(brute.get("accroche"), MAX["court"], nom="accroche"),
        "texte": _texte(brute.get("texte"), MAX["long"], nom="texte"),
        "hashtags": _hashtags(brute.get("hashtags")),
        "appel_action": _texte(brute.get("appel_action"), MAX["court"], nom="appel_action"),
        "destination": _texte(brute.get("destination"), 100, obligatoire=False, nom="destination"),
        "slides": [], "plans": [], "ambiance_musicale": "",
        "visuel": _visuel(brute.get("visuel"), fmt),
        "creneau": _creneau(brute.get("creneau")),
    }
    reseaux = [_choix(r, RESEAUX, "reseaux") for r in _liste(brute.get("reseaux"), "reseaux", 2)]
    idee["reseaux"] = sorted(set(reseaux)) or ["instagram"]
    fonctions = [_texte(f, 60, nom="fonctionnalite") for f in _liste(brute.get("fonctionnalites"), "fonctionnalites", 6)]
    theme = (profil["criteres"]["theme"].get(str(brute.get("theme") or "").strip().lower()) or {}) if avec_criteres \
        else {"fonctionnalite": True}
    if not fonctions and theme.get("fonctionnalite"):
        raise IdeeInvalide("aucune fonctionnalité citée")
    if any(f not in fonctionnalites_verifiees for f in fonctions):
        raise IdeeInvalide("fonctionnalité non vérifiée dans le dépôt")
    idee["fonctionnalites"] = list(dict.fromkeys(fonctions))
    if fmt == "carrousel":
        for i, s in enumerate(_liste(brute.get("slides"), "slides", 10), 1):
            if not isinstance(s, dict):
                raise IdeeInvalide("slide invalide")
            idee["slides"].append({"numero": i, "titre": _texte(s.get("titre"), 120, nom="slide.titre"),
                                   "texte": _texte(s.get("texte"), MAX["moyen"], nom="slide.texte")})
        if len(idee["slides"]) < 2:
            raise IdeeInvalide("un carrousel compte au moins 2 slides")
    if fmt in FORMATS_VIDEO:
        for i, p in enumerate(_liste(brute.get("plans"), "plans", 20), 1):
            if not isinstance(p, dict):
                raise IdeeInvalide("plan invalide")
            duree = p.get("duree_s")
            if not isinstance(duree, (int, float)) or isinstance(duree, bool) or not 0.5 <= duree <= 60:
                raise IdeeInvalide("plan : durée en secondes de 0,5 à 60")
            idee["plans"].append({"numero": i, "duree_s": round(float(duree), 1),
                                  "ecran": _texte(p.get("ecran"), 300, nom="plan.ecran"),
                                  "surimpression": _texte(p.get("surimpression"), 150, obligatoire=False,
                                                          nom="plan.surimpression"),
                                  "voix_off": _texte(p.get("voix_off"), 300, obligatoire=False, nom="plan.voix_off")})
        if not idee["plans"]:
            raise IdeeInvalide("un réel ou une story a au moins un plan")
        if sum(p["duree_s"] for p in idee["plans"]) > (60 if fmt == "story" else 90):
            raise IdeeInvalide("vidéo trop longue")
        idee["ambiance_musicale"] = _texte(brute.get("ambiance_musicale"), MAX["court"], nom="ambiance_musicale")
    if avec_criteres:
        _ajouter_criteres(idee, brute, profil)
    maintenant = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    idee.update({"id": uuid.uuid4().hex[:12], "produit": produit, "statut": "draft", "motif_refus": "",
                 "texte_propose": idee["texte"], "cree_le": maintenant, "modifie_le": maintenant})
    return idee
