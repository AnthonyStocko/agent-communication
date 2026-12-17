"""Agent communication : idées de contenu pour promouvoir les applications sur les réseaux sociaux.

Bibliothèque installée comme dépendance dans l'agent chef (agent-manager) et appelée dans son processus, sans
serveur. Chaque application est un « profil produit » déclaratif (agent_communication/produits/*.json, ou dossier
COMMUNICATION_PROFILS_DIR) ; le premier est Mon guide (`monguide`). L'agent ne publie jamais rien sur les réseaux.
Sa seule écriture hors de ses données : les livrables du site vitrine (CHARTE.md, textes, DECISIONS.md), dans le
seul dépôt de perimetre.json (AnthonyStocko/monguide-site) ; le dépôt de l'application reste en lecture seule.

Chaque fonction renvoie un dictionnaire avec une clé « resume » (texte prêt à afficher) ; `texte(resultat)` en fait
un texte complet pour une discussion. Une action qui écrit se fait en deux temps : `preparer_...` vérifie et dit ce
qui sera fait, sans rien lire au dehors ni écrire, puis la fonction d'exécution agit, après confirmation.
`ErreurCommunication` est levée quand une demande est refusée ou impossible ; son message est prêt à afficher.

Exemple, dans l'agent chef :

    import agent_communication as communication

    communication.configurer(valeurs_du_coffre, rediger=llm.ask_json)   # rediger(consigne) -> dict (JSON)

    print(communication.texte(communication.profils()))
    demande = communication.preparer_generation("monguide", nombre=5)     # ne lit rien, n'écrit rien
    print(demande["resume"])                                              # à montrer, puis attendre un « oui »
    resultat = communication.generer("monguide", nombre=5)                # lit le dépôt, range des brouillons
    print(communication.texte(resultat))

    communication.idees("monguide", statut="draft")                       # lecture : idées en JSON strict
    communication.preparer_decision(id_idee, "refuser", motif="trop commercial")   # ne modifie rien
    communication.decider(id_idee, "refuser", motif="trop commercial")             # après confirmation
    communication.decider(id_idee, "valider", texte="Texte retouché…")             # validation avec édition

    communication.preparer_planning("monguide")    # planning de la semaine suivante, sans rien écrire
    communication.planifier("monguide")            # après confirmation
    communication.preparer_frequence("monguide", 4); communication.regler_frequence("monguide", 4)
    communication.calendrier("monguide"); communication.lecons("monguide"); communication.etat()

    # Profil avec critères de variété (Mon guide) : 9 prochaines publications, deux idées par créneau
    communication.planifier("monguide", prochaines=9)       # complète les créneaux et les stories, ne remplace rien
    communication.apercu("monguide")                        # créneaux, idées au choix, état des règles (lecture seule)
    communication.preparer_choix("monguide", date, heure, id_idee); communication.choisir("monguide", date, heure, id_idee)
    communication.inscrire_etablissement("monguide", nom, commune, id_brouillon)   # séjour demandé par un établissement

    communication.preparer_livrable("monguide", "charte")   # site vitrine : ne lit rien, n'écrit rien
    communication.livrer("monguide", "charte")              # après confirmation : CHARTE.md + DECISIONS.md
    communication.livrer("monguide", "textes")              # textes/<page>.md + DECISIONS.md, selon la charte
"""
from agent_communication import affichage, generation, memoire, site_vitrine
from agent_communication import catalogue as _profils
from agent_communication import planning as _calendrier
from agent_communication import stockage
from agent_communication.config import SCHEMA_CONFIGURATION, configurer
from agent_communication.erreurs import ErreurCommunication
from agent_communication.format_idee import SCHEMA, STATUTS

preparer_generation = generation.preparer_generation
generer = generation.generer
preparer_decision = memoire.preparer_decision
decider = memoire.decider
preparer_planning = _calendrier.preparer_planning
planifier = _calendrier.planifier
apercu = _calendrier.apercu
preparer_choix = _calendrier.preparer_choix
choisir = _calendrier.choisir
preparer_inscription = _calendrier.preparer_inscription
inscrire_etablissement = _calendrier.inscrire_etablissement
preparer_frequence = _calendrier.preparer_frequence
regler_frequence = _calendrier.regler_frequence
preparer_livrable = site_vitrine.preparer_livrable
livrer = site_vitrine.livrer
texte = affichage.texte


def profils():
    """Produits disponibles (lecture des profils seulement, aucun appel extérieur)."""
    donnees = stockage.lire()
    liste = [{"cle": p["cle"], "nom": p["nom"], "depot": p["depot"], "reseaux": p["reseaux"],
              "frequence_hebdo": _calendrier.frequence(donnees, p)} for p in _profils.charger_tous().values()]
    return {"resume": f"{len(liste)} produit(s) suivi(s).", "produits": liste}


def idees(produit=None, statut=None):
    """Idées rangées, des plus récentes aux plus anciennes, au format JSON strict (lecture seule)."""
    statut = str(statut or "").strip().lower()
    if statut and statut not in STATUTS:
        raise ErreurCommunication("Statut inconnu : " + ", ".join(STATUTS) + ".")
    cle = _profils.charger(produit)["cle"] if produit else ""
    liste = [i for i in stockage.lire()["idees"].values()
             if (not cle or i["produit"] == cle) and (not statut or i["statut"] == statut)]
    liste.sort(key=lambda i: i["cree_le"], reverse=True)
    return {"resume": f"{len(liste)} idée(s)" + (f" au statut {statut}" if statut else "") + ".", "idees": liste}


def idee(id_idee):
    """Une idée, par son identifiant (lecture seule)."""
    i = stockage.lire()["idees"].get(str(id_idee or "").strip())
    if not i:
        raise ErreurCommunication("Idée introuvable.")
    return {"resume": f"Idée {i['id']} ({i['statut']}).", "idee": i}


def calendrier(produit=None, semaine=None):
    """Plannings enregistrés (lecture seule)."""
    return _calendrier.lire(produit, semaine)


def lecons(produit):
    """Ce que l'agent a retenu des décisions sur ce produit (lecture seule)."""
    cle = _profils.charger(produit)["cle"]
    return memoire.lecons(stockage.lire(), cle)


def schema_idee():
    """Forme d'une idée, pour l'interface."""
    return {"resume": "Forme JSON d'une idée de contenu.", "schema": SCHEMA}


def etat(produit=None):
    """Vue d'ensemble : idées par statut, dernière génération, fréquence (lecture seule, aucun appel extérieur)."""
    donnees = stockage.lire()
    tous = _profils.charger_tous()
    cles = [_profils.charger(produit)["cle"]] if produit else sorted(tous)
    produits, lignes = [], []
    for cle in cles:
        compte = {s: 0 for s in STATUTS}
        for i in donnees["idees"].values():
            if i["produit"] == cle:
                compte[i["statut"]] = compte.get(i["statut"], 0) + 1
        gen = donnees["generations"].get(cle) or {}
        freq = _calendrier.frequence(donnees, tous[cle])
        livraison = (donnees["livraisons"].get(cle) or [{}])[-1]
        produits.append({"cle": cle, "nom": tous[cle]["nom"], "depot": tous[cle]["depot"], "idees": compte,
                         "derniere_generation": gen.get("date", ""), "frequence_hebdo": freq,
                         "site": (tous[cle].get("site") or {}).get("depot", ""), "derniere_livraison": livraison})
        lignes.append(f"{tous[cle]['nom']} : {compte['draft']} à valider, {compte['approved']} validée(s), "
                      f"{compte['published']} publiée(s), {compte['rejected']} refusée(s) ; {freq} publication(s) "
                      f"par semaine ; dernière génération : {gen.get('date', '')[:10] or 'jamais'}."
                      + (f" Dernière livraison au site : {livraison['livrable']} le {livraison['date'][:10]}."
                         if livraison.get("livrable") and livraison.get("date") else ""))
    return {"resume": " ".join(lignes) or "Aucun produit.", "produits_etat": produits}


__all__ = ["ErreurCommunication", "SCHEMA", "SCHEMA_CONFIGURATION", "apercu", "calendrier", "choisir", "configurer",
           "decider", "etat", "generer", "idee", "idees", "inscrire_etablissement", "preparer_choix",
           "preparer_inscription", "lecons", "livrer", "planifier", "preparer_decision", "preparer_frequence", "preparer_generation",
           "preparer_livrable", "preparer_planning", "profils", "regler_frequence", "schema_idee", "texte"]
