"""Contrôles de qualité des données : une requête SQL par contrôle, renvoyant les lignes en défaut.

Zéro ligne = contrôle réussi. Chaque contrôle porte une dimension de qualité (exactitude,
complétude, fraîcheur, cohérence, unicité) et la décision prise face au défaut :
- « corrigé » : la valeur est rectifiée de façon certaine ;
- « exclu » : la ligne est écartée des calculs ;
- « signalé » : la ligne est gardée et le coach est averti dans le tableau de bord.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from .config import Config


@dataclass(frozen=True)
class Controle:
    code: str
    dimension: str
    titre: str
    decision: str
    pourquoi: str
    sql: str


@dataclass
class Resultat:
    code: str
    dimension: str
    titre: str
    decision: str
    pourquoi: str
    defauts: int
    exemples: list[dict] = field(default_factory=list)
    simple: str = ""
    impact: str = ""

    @property
    def ok(self) -> bool:
        return self.defauts == 0


CONTROLES: tuple[Controle, ...] = (
    # ---------------------------------------------------------------- unicité
    Controle(
        "U1",
        "Unicité",
        "Match présent deux fois dans le calendrier",
        "exclu",
        "Un match compté deux fois doublerait les minutes de ses joueurs.",
        "SELECT ma_no, COUNT(*) AS n FROM stg_matchs GROUP BY ma_no HAVING COUNT(*) > 1",
    ),
    Controle(
        "U2",
        "Unicité",
        "Joueur inscrit deux fois sur la même feuille",
        "exclu",
        "Une double inscription fausserait les minutes et les titularisations.",
        """SELECT ma_no, joueur_id, COUNT(*) AS n FROM stg_composition
           GROUP BY ma_no, joueur_id HAVING COUNT(*) > 1""",
    ),
    Controle(
        "U3",
        "Unicité",
        "Même numéro de maillot pour deux joueurs d'un match",
        "signalé",
        "Le numéro sert à repérer les joueurs : un doublon est une erreur de saisie.",
        """SELECT ma_no, maillot, COUNT(DISTINCT joueur_id) AS n FROM stg_composition
           GROUP BY ma_no, maillot HAVING COUNT(DISTINCT joueur_id) > 1""",
    ),
    # ---------------------------------------------------------------- exactitude
    Controle(
        "E1",
        "Exactitude",
        "Minute d'événement hors du match",
        "corrigé",
        "Une minute négative ou au-delà de la durée est ramenée dans le match.",
        """SELECT e.ma_no, e.type, e.minute, m.duree FROM stg_evenements e
           JOIN matchs m USING (ma_no) WHERE e.minute < 0 OR e.minute > m.duree""",
    ),
    Controle(
        "E2",
        "Exactitude",
        "Numéro de maillot invraisemblable (hors 1 à 99)",
        "signalé",
        "Un numéro absent ou hors bornes trahit une saisie incomplète.",
        """SELECT ma_no, joueur_id, maillot FROM stg_composition
           WHERE maillot IS NULL OR maillot NOT BETWEEN 1 AND 99""",
    ),
    Controle(
        "E3",
        "Exactitude",
        "Score manquant ou invraisemblable d'un match joué",
        "signalé",
        "Un score absent ou supérieur à 20 buts est presque sûrement une erreur.",
        """SELECT ma_no, date, buts_pour, buts_contre FROM matchs WHERE joue = 1 AND (
             buts_pour IS NULL OR buts_contre IS NULL OR buts_pour NOT BETWEEN 0 AND 20
             OR buts_contre NOT BETWEEN 0 AND 20)""",
    ),
    # ---------------------------------------------------------------- complétude
    Controle(
        "C1",
        "Complétude",
        "Match officiel joué sans feuille de match disponible",
        "signalé",
        "Ses minutes ne peuvent pas être comptées : les totaux sont sous-estimés. Les amicaux "
        "sont exclus : la FFF ne publie pas leurs feuilles, leur absence est normale.",
        """SELECT ma_no, date, equipe, adversaire FROM matchs
           WHERE joue = 1 AND feuille = 0 AND competition_type IN ('Championnat', 'Coupe')
           ORDER BY date""",
    ),
    Controle(
        "C2",
        "Complétude",
        "Moins de 11 titulaires sur la feuille",
        "signalé",
        "Équipe incomplète ou feuille mal saisie : à vérifier avec le coach.",
        """SELECT p.ma_no, m.date, m.equipe, SUM(p.role = 'titulaire') AS titulaires
           FROM participations p JOIN matchs m USING (ma_no)
           GROUP BY p.ma_no HAVING SUM(p.role = 'titulaire') < 11""",
    ),
    Controle(
        "C3",
        "Complétude",
        "Buts du club sans buteur saisi",
        "signalé",
        "Les buts non attribués manquent dans les statistiques individuelles.",
        """SELECT m.ma_no, m.date, m.equipe, m.buts_pour,
                  (SELECT COUNT(*) FROM evenements e WHERE e.ma_no = m.ma_no
                     AND e.camp = 'club' AND e.type = 'but') AS buteurs_saisis
           FROM matchs m WHERE m.feuille = 1 AND m.buts_pour > (
             SELECT COUNT(*) FROM evenements e WHERE e.ma_no = m.ma_no
               AND e.camp = 'club' AND e.type = 'but')""",
    ),
    Controle(
        "C4",
        "Complétude",
        "Match officiel passé toujours « à venir »",
        "signalé",
        "Match officiel reporté, annulé ou résultat jamais saisi. Les amicaux sont exclus : "
        "la FFF ne publie presque jamais leur résultat.",
        """SELECT ma_no, date, equipe, adversaire, competition_type FROM matchs
           WHERE statut = 'à venir' AND date < date(:ref, '-2 day')
             AND competition_type IN ('Championnat', 'Coupe')""",
    ),
    # ---------------------------------------------------------------- fraîcheur
    Controle(
        "F1",
        "Fraîcheur",
        "Dernière collecte trop ancienne",
        "signalé",
        "Au-delà de quelques jours, les derniers matchs manquent au tableau de bord.",
        """SELECT valeur AS derniere_collecte FROM meta WHERE cle = 'derniere_collecte'
           AND (valeur = '' OR julianday(:ref) - julianday(substr(valeur, 1, 10)) > :fraicheur)""",
    ),
    # ---------------------------------------------------------------- cohérence
    Controle(
        "K1",
        "Cohérence",
        "Remplacement ou exclusion impossible",
        "signalé",
        "Sortie d'un joueur absent du terrain, entrée d'un joueur déjà en jeu… "
        "Minutes calculées au mieux.",
        """SELECT ma_no, code, minute, joueur_id, message FROM stg_anomalies
           WHERE code NOT IN ('minute_hors_match', 'minute_negative')""",
    ),
    Controle(
        "K2",
        "Cohérence",
        "Minutes de l'équipe différentes de 11 × durée − exclusions",
        "signalé",
        "La somme des minutes des joueurs doit égaler le temps de jeu disponible.",
        """WITH t AS (SELECT ma_no, SUM(minutes) AS total, SUM(role = 'titulaire') AS nt
                      FROM participations GROUP BY ma_no),
                r AS (SELECT e.ma_no, SUM(m.duree - MIN(e.minute, m.duree)) AS perte
                      FROM evenements e JOIN matchs m USING (ma_no)
                      WHERE e.camp = 'club' AND e.type = 'carton-rouge' AND EXISTS (
                        SELECT 1 FROM participations p WHERE p.ma_no = e.ma_no
                          AND p.joueur_id = e.joueur_id AND p.participe = 1)
                      GROUP BY e.ma_no),
                b AS (SELECT e.ma_no, SUM(MIN(:blanc, m.duree - MIN(e.minute, m.duree))) AS perte
                      FROM evenements e JOIN matchs m USING (ma_no)
                      WHERE e.camp = 'club' AND e.type = 'carton-blanc' AND EXISTS (
                        SELECT 1 FROM participations p WHERE p.ma_no = e.ma_no
                          AND p.joueur_id = e.joueur_id AND p.participe = 1)
                      GROUP BY e.ma_no)
           SELECT m.ma_no, m.date, m.equipe, t.total,
                  t.nt * m.duree - COALESCE(r.perte, 0) - COALESCE(b.perte, 0) AS attendu
           FROM matchs m JOIN t USING (ma_no) LEFT JOIN r USING (ma_no) LEFT JOIN b USING (ma_no)
           WHERE t.total <> t.nt * m.duree - COALESCE(r.perte, 0) - COALESCE(b.perte, 0)""",
    ),
    Controle(
        "K3",
        "Cohérence",
        "Joueur entré en jeu dans deux matchs le même jour",
        "signalé",
        "Impossible en pratique : erreur de feuille, ou participation irrégulière à vérifier.",
        """SELECT p.joueur_id, m.date, COUNT(*) AS matchs, GROUP_CONCAT(m.equipe) AS equipes
           FROM participations p JOIN matchs m USING (ma_no) WHERE p.participe = 1
           GROUP BY p.joueur_id, m.date HAVING COUNT(*) > 1""",
    ),
    Controle(
        "K4",
        "Cohérence",
        "Match marqué joué mais daté dans le futur",
        "signalé",
        "Une date future pour un match joué indique une erreur de date.",
        "SELECT ma_no, date, equipe FROM matchs WHERE joue = 1 AND date > :ref",
    ),
)


# Explication en langage courant pour l'onglet « Données » du tableau de bord des coachs :
# ce qui a été détecté, puis ce que cela change pour eux.
EXPLICATIONS: dict[str, tuple[str, str]] = {
    "U1": (
        "Match présent deux fois sur le site de la FFF",
        "Corrigé automatiquement : il n'est compté qu'une fois. Rien à faire.",
    ),
    "U2": (
        "Joueur inscrit deux fois sur la même feuille",
        "Corrigé automatiquement : il n'est compté qu'une fois. Rien à faire.",
    ),
    "U3": (
        "Deux joueurs avec le même numéro sur une feuille",
        "Erreur de saisie : les minutes restent justes, seul le numéro affiché peut être faux.",
    ),
    "E1": (
        "Minute d'événement impossible (par exemple 134e minute)",
        "Corrigé automatiquement : la minute est ramenée dans la durée du match.",
    ),
    "E2": (
        "Numéro de maillot absent ou impossible",
        "Le numéro affiché pour ce joueur est faux ou vide ; ses minutes restent justes.",
    ),
    "E3": (
        "Score absent ou invraisemblable",
        "Le bilan du groupe peut être faux pour ce match.",
    ),
    "C1": (
        "Match officiel joué dont la feuille n'est pas en ligne",
        "Les minutes de ce match manquent pour tous les joueurs. Les amicaux ne sont pas "
        "concernés : la FFF ne publie pas leurs feuilles.",
    ),
    "C2": (
        "Moins de 11 titulaires sur la feuille",
        "Feuille incomplète ou équipe réduite : la composition est à vérifier.",
    ),
    "C3": (
        "Buts sans buteur indiqué sur la feuille",
        "Ces buts ne sont attribués à personne dans les statistiques individuelles.",
    ),
    "C4": (
        "Match officiel passé sans résultat",
        "Match reporté, annulé, ou résultat pas encore saisi par la FFF.",
    ),
    "F1": (
        "Données pas mises à jour depuis plus de 8 jours",
        "Les derniers matchs manquent : relancer la mise à jour.",
    ),
    "K1": (
        "Remplacement ou carton impossible (par exemple un joueur remplacé deux fois)",
        "Erreur de saisie sur la feuille : les minutes de ce match sont calculées au mieux.",
    ),
    "K2": (
        "Total des minutes de l'équipe incohérent",
        "Conséquence d'une erreur de feuille : les minutes de ce match sont approximatives "
        "(quelques minutes d'écart).",
    ),
    "K3": (
        "Joueur entré en jeu dans deux matchs le même jour",
        "Erreur de feuille probable, ou participation à vérifier.",
    ),
    "K4": (
        "Match joué daté dans le futur",
        "Erreur de date sur le site de la FFF.",
    ),
}


def executer_controles(con: sqlite3.Connection, cfg: Config, date_ref: str) -> list[Resultat]:
    params = {
        "ref": date_ref,
        "fraicheur": cfg.regles.fraicheur_max_jours,
        "blanc": cfg.regles.carton_blanc_minutes,
    }
    resultats = []
    for c in CONTROLES:
        lignes = [dict(r) for r in con.execute(c.sql, params).fetchall()]
        simple, impact = EXPLICATIONS.get(c.code, (c.titre, c.pourquoi))
        resultats.append(
            Resultat(
                c.code,
                c.dimension,
                c.titre,
                c.decision,
                c.pourquoi,
                len(lignes),
                lignes[:8],
                simple,
                impact,
            )
        )
    return resultats


def rapport_markdown(resultats: list[Resultat], titre: str, date_ref: str) -> str:
    ko = [r for r in resultats if not r.ok]
    lignes = [
        f"# {titre}",
        "",
        f"Date de référence : {date_ref}. "
        f"{len(resultats) - len(ko)} contrôle(s) réussi(s) sur {len(resultats)}.",
        "",
        "| Code | Dimension | Contrôle | Défauts | Décision |",
        "|---|---|---|---:|---|",
    ]
    for r in resultats:
        etat = "0 ✅" if r.ok else f"{r.defauts} ⚠️"
        lignes.append(f"| {r.code} | {r.dimension} | {r.titre} | {etat} | {r.decision} |")
    if ko:
        lignes += ["", "## Détail des défauts", ""]
        for r in ko:
            lignes.append(f"### {r.code} · {r.titre} ({r.decision})")
            lignes.append("")
            lignes.append(r.pourquoi)
            lignes.append("")
            for ex in r.exemples:
                lignes.append("- " + ", ".join(f"{k}={v}" for k, v in ex.items()))
            if r.defauts > len(r.exemples):
                lignes.append(f"- … et {r.defauts - len(r.exemples)} autre(s)")
            lignes.append("")
    return "\n".join(lignes) + "\n"
