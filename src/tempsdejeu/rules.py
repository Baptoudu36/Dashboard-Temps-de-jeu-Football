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
    """Participation en équipe inférieure (principe de l'art. 167 RG FFF).

    Un joueur qui a disputé plus de N matchs de championnat avec les équipes au-dessus d'un
    groupe ne peut plus jouer en championnat dans ce groupe. Pour chaque joueur et chaque
    groupe inférieur concerné : nombre de matchs joués au-dessus, matchs restants et statut
    « bloqué » (seuil dépassé) ou « attention » (proche du seuil).
    """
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

    # niveau le plus bas auquel chaque joueur a joué cette saison (matchs officiels) :
    # seuls les joueurs susceptibles de redescendre sont signalés, sinon tous les titulaires
    # du groupe le plus haut seraient listés chaque semaine
    plus_bas = dict(
        con.execute(
            f"""SELECT p.joueur_id, MAX(m.niveau) FROM participations p JOIN matchs m USING (ma_no)
               WHERE p.participe = 1 AND m.date <= ? AND m.competition_type IN {OFFICIELS}
               GROUP BY p.joueur_id""",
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
                statut = "bloqué" if n_sup > r.brule_seuil_matchs else "attention"
                details.append(
                    {
                        "equipe": eq.code,
                        "matchs_sup": n_sup,
                        "restants": max(0, r.brule_seuil_matchs - n_sup),
                        "statut": statut,
                    }
                )
        if details:
            alertes.append(
                {
                    "joueur": joueur,
                    "details": details,
                    "interdites": [d["equipe"] for d in details if d["statut"] == "bloqué"],
                    "seuil": r.brule_seuil_matchs,
                }
            )
    alertes.sort(key=lambda a: (-len(a["interdites"]), -max(d["matchs_sup"] for d in a["details"])))
    return alertes


def regle_dernier_match(con: sqlite3.Connection, cfg: Config, ref: str) -> list[dict]:
    """Entré en jeu lors du dernier match de championnat d'une équipe supérieure.

    Pour le prochain match de chaque équipe inférieure : si l'équipe supérieure ne joue pas
    de match officiel le même jour ou le lendemain, les joueurs entrés en jeu lors de son
    **dernier match de championnat avant cette date** ne peuvent pas descendre.
    - Si ce dernier match est déjà joué : on liste les joueurs (seulement ceux qui ont déjà joué
      cette saison au niveau de l'équipe inférieure ou plus bas).
    - S'il reste à jouer (ex. : R2 le samedi, R3 le dimanche) : les joueurs ne sont pas encore
      connus ; on l'indique (`en_attente`) au lieu de lister ceux du match précédent.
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
        bloques: dict[str, dict] = {}
        en_attente: list[dict] = []
        for sup in [e for e in cfg.equipes if e.niveau < inf.niveau]:
            joue_aussi = con.execute(
                """SELECT 1 FROM matchs WHERE equipe = ?
                   AND competition_type IN ('Championnat', 'Coupe') AND date BETWEEN ? AND ?
                   LIMIT 1""",
                (sup.code, j_inf.isoformat(), (j_inf + timedelta(1)).isoformat()),
            ).fetchone()
            if joue_aussi:
                continue  # l'équipe supérieure joue le même jour ou le lendemain
            intercale = con.execute(
                """SELECT date FROM matchs WHERE equipe = ? AND joue = 0
                   AND competition_type = 'Championnat' AND date >= ? AND date < ?
                   ORDER BY date DESC LIMIT 1""",
                (sup.code, ref, j_inf.isoformat()),
            ).fetchone()
            if intercale:
                en_attente.append({"equipe": sup.code, "date": intercale["date"]})
                continue
            dernier = con.execute(
                """SELECT ma_no, date FROM matchs WHERE equipe = ? AND joue = 1 AND feuille = 1
                   AND competition_type = 'Championnat' AND date <= ? ORDER BY date DESC LIMIT 1""",
                (sup.code, ref),
            ).fetchone()
            if not dernier:
                continue
            joueurs = con.execute(
                """SELECT p.joueur_id FROM participations p WHERE p.ma_no = ? AND p.participe = 1
                   AND EXISTS (SELECT 1 FROM participations q JOIN matchs m USING (ma_no)
                               WHERE q.joueur_id = p.joueur_id AND q.participe = 1
                               AND m.niveau >= ?)""",
                (dernier["ma_no"], inf.niveau),
            ).fetchall()
            for j in joueurs:
                bloques.setdefault(j["joueur_id"], {"equipe": sup.code, "date": dernier["date"]})
        if bloques or en_attente:
            alertes.append(
                {
                    "equipe": inf.code,
                    "date": prochain["date"],
                    "adversaire": prochain["adversaire"],
                    "joueurs": [{"joueur": j, **r} for j, r in sorted(bloques.items())],
                    "en_attente": en_attente,
                }
            )
    return alertes


def cartons(con: sqlite3.Connection, cfg: Config, ref: str) -> list[dict]:
    """Suspensions et avertissements, sur les matchs officiels (championnat et coupes).

    - 3 avertissements (seuil) sur 10 matchs officiels du joueur (fenêtre) = suspension.
      Le compteur repart de zéro après chaque suspension.
    - Un carton rouge = suspension (durée fixée par la commission de discipline).
    Le joueur est affiché « suspendu » tant qu'il n'a pas rejoué de match officiel depuis le
    carton qui a déclenché la suspension (et au plus `suspension_recente_jours` jours) ;
    « 1 carton de la suspension » quand il lui manque un seul avertissement.
    """
    r = cfg.regles
    d_ref = _d(ref)
    lignes = con.execute(
        f"""SELECT p.joueur_id, m.date, p.cj, p.cr FROM participations p JOIN matchs m USING (ma_no)
           WHERE m.competition_type IN {OFFICIELS} AND m.date <= ? AND p.participe = 1
           ORDER BY m.date, m.heure""",
        (ref,),
    ).fetchall()
    hist: dict[str, list] = defaultdict(list)
    for ligne in lignes:
        hist[ligne["joueur_id"]].append(ligne)

    alertes = []
    for joueur, matchs in hist.items():
        avertis: list[int] = []  # positions (dans les matchs du joueur) des avertissements
        declencheur: tuple[int, str, str] | None = None  # (position, date, raison)
        for i, m in enumerate(matchs):
            avertis = [k for k in avertis if k > i - r.avertissements_fenetre_matchs]
            avertis += [i] * m["cj"]
            if m["cr"]:
                declencheur, avertis = (i, m["date"], "carton rouge"), []
            elif len(avertis) >= r.avertissements_seuil:
                raison = (
                    f"{r.avertissements_seuil} avertissements en "
                    f"{r.avertissements_fenetre_matchs} matchs"
                )
                declencheur, avertis = (i, m["date"], raison), []
        dernier = len(matchs) - 1
        if (
            declencheur
            and declencheur[0] == dernier
            and (d_ref - _d(declencheur[1])).days <= r.suspension_recente_jours
        ):
            statut, raison, date_carton = "suspendu", declencheur[2], declencheur[1]
        elif len(avertis) == r.avertissements_seuil - 1:
            statut = "attention"
            raison = (
                f"{len(avertis)} avertissements sur ses "
                f"{r.avertissements_fenetre_matchs} derniers matchs"
            )
            date_carton = matchs[avertis[-1]]["date"]
        else:
            continue
        alertes.append(
            {
                "joueur": joueur,
                "statut": statut,
                "raison": raison,
                "avertissements": len(avertis),
                "seuil": r.avertissements_seuil,
                "fenetre": min(len(matchs), r.avertissements_fenetre_matchs),
                "date": date_carton,
            }
        )
    ordre = {"suspendu": 0, "attention": 1}
    alertes.sort(key=lambda a: (ordre[a["statut"]], a["date"]), reverse=False)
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
