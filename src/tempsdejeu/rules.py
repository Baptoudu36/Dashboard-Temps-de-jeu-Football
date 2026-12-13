"""Alertes d'aide à la décision pour les coachs, calculées à une date de référence.

Ces alertes sont INDICATIVES : elles appliquent des seuils configurables (config/club.toml)
qui reprennent le principe des règlements, sans remplacer les décisions officielles
(commission de discipline, District, Ligue).
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import date, timedelta

from .config import Config

OFFICIELS = ("Championnat", "Coupe")


def _d(s: str) -> date:
    return date.fromisoformat(s)


def joueurs_brules(con: sqlite3.Connection, cfg: Config, ref: str) -> list[dict]:
    """Règle des matchs cumulés : plus de N matchs de championnat en équipe(s) supérieure(s)."""
    r = cfg.regles
    lignes = con.execute(
        """SELECT p.joueur_id, m.niveau, COUNT(*) AS n FROM participations p
           JOIN matchs m USING (ma_no)
           WHERE p.participe = 1 AND m.competition_type = 'Championnat' AND m.date <= ?
           GROUP BY p.joueur_id, m.niveau""",
        (ref,),
    ).fetchall()
    par_joueur: dict[str, dict[int, int]] = defaultdict(dict)
    for ligne in lignes:
        par_joueur[ligne["joueur_id"]][ligne["niveau"]] = ligne["n"]

    # niveau le plus bas auquel chaque joueur a joué cette saison (toutes compétitions) :
    # seuls les joueurs susceptibles de redescendre sont signalés (sinon tous les titulaires
    # de S1 seraient listés chaque semaine)
    plus_bas = dict(
        con.execute(
            """SELECT p.joueur_id, MAX(m.niveau) FROM participations p JOIN matchs m USING (ma_no)
               WHERE p.participe = 1 AND m.date <= ? GROUP BY p.joueur_id""",
            (ref,),
        ).fetchall()
    )
    alertes = []
    for joueur, niveaux in par_joueur.items():
        details = []
        for eq in cfg.equipes[1:]:
            if plus_bas.get(joueur, 0) < eq.niveau:
                continue
            n_sup = sum(n for niv, n in niveaux.items() if niv < eq.niveau)
            if n_sup >= r.brule_alerte_a_partir_de:
                statut = "brûlé" if n_sup > r.brule_seuil_matchs else "attention"
                details.append({"equipe": eq.code, "matchs_sup": n_sup, "statut": statut})
        if details:
            interdites = [d["equipe"] for d in details if d["statut"] == "brûlé"]
            alertes.append(
                {
                    "joueur": joueur,
                    "details": details,
                    "interdites": interdites,
                    "seuil": r.brule_seuil_matchs,
                }
            )
    alertes.sort(key=lambda a: (-len(a["interdites"]), -max(d["matchs_sup"] for d in a["details"])))
    return alertes


def regle_dernier_match(con: sqlite3.Connection, cfg: Config, ref: str) -> list[dict]:
    """Entré en jeu lors du dernier match de championnat d'une équipe supérieure.

    Pour chaque équipe inférieure, liste les joueurs qui ne peuvent pas la rejoindre pour
    son prochain match si l'équipe supérieure ne joue pas le même jour ou le lendemain.
    On ne retient que les joueurs ayant déjà joué cette saison au niveau de l'équipe inférieure.
    """
    if not cfg.regles.brule_regle_dernier_match:
        return []
    alertes = []
    for inf in cfg.equipes[1:]:
        prochain = con.execute(
            """SELECT date, adversaire FROM matchs WHERE equipe = ? AND joue = 0
               AND statut = 'à venir' AND date >= ? ORDER BY date LIMIT 1""",
            (inf.code, ref),
        ).fetchone()
        if not prochain:
            continue
        j_inf = _d(prochain["date"])
        bloques: dict[str, str] = {}
        for sup in [e for e in cfg.equipes if e.niveau < inf.niveau]:
            dernier = con.execute(
                """SELECT ma_no, date FROM matchs WHERE equipe = ? AND joue = 1 AND feuille = 1
                   AND competition_type = 'Championnat' AND date <= ? ORDER BY date DESC LIMIT 1""",
                (sup.code, ref),
            ).fetchone()
            if not dernier:
                continue
            prochain_sup = con.execute(
                """SELECT date FROM matchs WHERE equipe = ? AND joue = 0
                   AND competition_type IN ('Championnat', 'Coupe') AND date >= ?
                   ORDER BY date LIMIT 1""",
                (sup.code, ref),
            ).fetchone()
            if prochain_sup and timedelta(0) <= _d(prochain_sup["date"]) - j_inf <= timedelta(1):
                continue  # l'équipe supérieure joue le même jour ou le lendemain
            joueurs = con.execute(
                """SELECT p.joueur_id FROM participations p WHERE p.ma_no = ? AND p.participe = 1
                   AND EXISTS (SELECT 1 FROM participations q JOIN matchs m USING (ma_no)
                               WHERE q.joueur_id = p.joueur_id AND q.participe = 1
                               AND m.niveau >= ?)""",
                (dernier["ma_no"], inf.niveau),
            ).fetchall()
            for j in joueurs:
                bloques.setdefault(j["joueur_id"], f"{sup.code} le {dernier['date']}")
        if bloques:
            alertes.append(
                {
                    "equipe": inf.code,
                    "date": prochain["date"],
                    "adversaire": prochain["adversaire"],
                    "joueurs": [{"joueur": j, "raison": r} for j, r in sorted(bloques.items())],
                }
            )
    return alertes


def cartons(con: sqlite3.Connection, cfg: Config, ref: str) -> list[dict]:
    r = cfg.regles
    lignes = con.execute(
        f"""SELECT p.joueur_id, m.date, p.cj, p.cr FROM participations p JOIN matchs m USING (ma_no)
           WHERE m.competition_type IN {OFFICIELS} AND m.date <= ? ORDER BY m.date DESC""",
        (ref,),
    ).fetchall()
    hist: dict[str, list] = defaultdict(list)
    for ligne in lignes:
        hist[ligne["joueur_id"]].append(ligne)
    alertes = []
    for joueur, matchs in hist.items():
        fenetre = matchs[: r.avertissements_fenetre_matchs]
        cj = sum(m["cj"] for m in fenetre)
        rouge_recent = matchs[0]["cr"] > 0 and (_d(ref) - _d(matchs[0]["date"])).days <= 21
        if rouge_recent:
            statut = "carton rouge récent"
        elif cj >= r.avertissements_seuil:
            statut = "suspension probable"
        elif cj == r.avertissements_seuil - 1:
            statut = "attention"
        else:
            continue
        alertes.append(
            {
                "joueur": joueur,
                "avertissements": cj,
                "fenetre": len(fenetre),
                "seuil": r.avertissements_seuil,
                "statut": statut,
                "dernier_carton": next((m["date"] for m in matchs if m["cj"] or m["cr"]), None),
            }
        )
    ordre = {"carton rouge récent": 0, "suspension probable": 1, "attention": 2}
    alertes.sort(key=lambda a: (ordre[a["statut"]], -a["avertissements"]))
    return alertes


def charge(con: sqlite3.Connection, cfg: Config, ref: str) -> dict[str, list[dict]]:
    r = cfg.regles
    d_ref = _d(ref)
    lignes = con.execute(
        """SELECT p.joueur_id, m.date, p.minutes, p.participe, m.duree FROM participations p
           JOIN matchs m USING (ma_no) WHERE m.date <= ? AND m.date > ?""",
        (ref, (d_ref - timedelta(days=28)).isoformat()),
    ).fetchall()
    stats: dict[str, dict] = defaultdict(
        lambda: {"m7": 0, "n7": 0, "f28": 0, "m28": 0, "dispo28": 0}
    )
    for ligne in lignes:
        s = stats[ligne["joueur_id"]]
        age = (d_ref - _d(ligne["date"])).days
        s["f28"] += 1
        s["m28"] += ligne["minutes"]
        s["dispo28"] += ligne["duree"]
        if age < 7 and ligne["participe"]:
            s["m7"] += ligne["minutes"]
            s["n7"] += 1
    enchainement, sous_utilises = [], []
    for joueur, s in stats.items():
        if s["n7"] >= r.charge_alerte_matchs_7j and s["m7"] >= r.charge_alerte_minutes_7j:
            enchainement.append({"joueur": joueur, "matchs_7j": s["n7"], "minutes_7j": s["m7"]})
        pct = round(100 * s["m28"] / s["dispo28"]) if s["dispo28"] else 0
        if s["f28"] >= r.sous_utilise_feuilles_28j and pct < r.sous_utilise_pct:
            sous_utilises.append(
                {"joueur": joueur, "feuilles_28j": s["f28"], "minutes_28j": s["m28"], "pct": pct}
            )
    enchainement.sort(key=lambda a: -a["minutes_7j"])
    sous_utilises.sort(key=lambda a: a["pct"])
    return {"enchainement": enchainement, "sous_utilises": sous_utilises}


def toutes_les_alertes(con: sqlite3.Connection, cfg: Config, ref: str) -> dict:
    ch = charge(con, cfg, ref)
    return {
        "brules": joueurs_brules(con, cfg, ref),
        "dernier_match": regle_dernier_match(con, cfg, ref),
        "cartons": cartons(con, cfg, ref),
        "enchainement": ch["enchainement"],
        "sous_utilises": ch["sous_utilises"],
    }
