"""Mise en texte des résultats, prête à afficher dans une discussion."""

NOMS_FORMATS = {"post_image": "post image", "carrousel": "carrousel", "reel": "réel", "story": "story",
                "capture_mise_en_scene": "capture mise en scène", "avant_apres": "avant/après",
                "infographie": "infographie", "mini_tuto": "mini-tuto"}
NOMS_STATUTS = {"draft": "brouillon", "approved": "validée", "rejected": "refusée", "published": "publiée"}


def idee(i, detail=True):
    lignes = [f"• [{i['id']}] {NOMS_FORMATS.get(i['format'], i['format'])} — {NOMS_STATUTS.get(i['statut'], i['statut'])}"
              f" — objectif {i['objectif']} — {i['creneau']['jour']} {i['creneau']['heure']}",
              f"  Accroche : {i['accroche']}"]
    if not detail:
        return "\n".join(lignes)
    lignes.append(f"  Cible : {i['cible']}" + (f" — destination : {i['destination']}" if i.get("destination") else ""))
    lignes.append("  Texte : " + i["texte"].replace("\n", "\n  "))
    if i.get("hashtags"):
        lignes.append("  " + " ".join(i["hashtags"]))
    lignes.append(f"  Appel à l'action : {i['appel_action']}")
    for s in i.get("slides") or []:
        lignes.append(f"  Slide {s['numero']} — {s['titre']} : {s['texte']}")
    for p in i.get("plans") or []:
        lignes.append(f"  Plan {p['numero']} ({p['duree_s']:g} s) : {p['ecran']}"
                      + (f" | surimpression : {p['surimpression']}" if p.get("surimpression") else "")
                      + (f" | voix off : {p['voix_off']}" if p.get("voix_off") else ""))
    if i.get("ambiance_musicale"):
        lignes.append(f"  Musique : {i['ambiance_musicale']}")
    v = i.get("visuel") or {}
    lignes.append(f"  Visuel : {v.get('description', '')}")
    if v.get("prompt_image"):
        lignes.append(f"  Prompt image : {v['prompt_image']}")
    for c in v.get("captures") or []:
        lignes.append(f"  Capture : {c['ecran']} — {c['etat']} — {c['recadrage']}")
    if i.get("motif_refus"):
        lignes.append(f"  Motif du refus : {i['motif_refus']}")
    return "\n".join(lignes)


def texte(resultat):
    """Texte prêt à afficher pour tout résultat de l'agent (dictionnaire avec une clé « resume »)."""
    if not isinstance(resultat, dict):
        return str(resultat or "")
    parties = [str(resultat.get("resume") or "")]
    if resultat.get("idee"):
        parties.append(idee(resultat["idee"]))
    liste = resultat.get("idees") or []
    for i in liste:
        parties.append(idee(i, detail=len(liste) <= 5))
    for p in resultat.get("planning") or []:
        parties.append(f"• {p['jour']} {p['date']} {p['heure']} : "
                       + (f"[{p['id']}] {NOMS_FORMATS.get(p['format'], p['format'])} — {p['accroche']}"
                          + (" (à valider)" if p.get("statut") == "draft" else "") if p.get("id") else "aucune idée"))
    for s in resultat.get("semaines") or []:
        parties.append(f"{s['produit']}, semaine {s['semaine']} :")
        for p in s["planning"]:
            parties.append(f"  • {p['jour']} {p['date']} {p['heure']} : "
                           + (f"[{p['id']}] {p.get('accroche', '')} ({NOMS_STATUTS.get(p['statut'], 'supprimée')})"
                              if p.get("id") else "aucune idée"))
    for p in resultat.get("produits") or []:
        parties.append(f"• {p['cle']} — {p['nom']} ({p['depot']}) : {p['frequence_hebdo']} publication(s) par semaine")
    for m in resultat.get("motifs_refus") or []:
        parties.append(f"• refus « {m['motif']} » : {m['nombre']}")
    for t in resultat.get("tendances") or []:
        parties.append(f"• {t}")
    for chemin in resultat.get("fichiers_site") or []:
        parties.append(f"• {chemin}")
    for d in resultat.get("decisions_notees") or []:
        parties.append(f"• Décision : {d['decision']} — raison : {d['raison']}")
    return "\n".join(p for p in parties if p)
