"""Transformation : données brutes minimisées -> base SQLite (tables de travail, tables finales).

Tables de travail (préfixe stg_) : copie fidèle des fichiers bruts, défauts compris.
Tables finales : matchs, joueurs, participations, evenements (après décisions qualité).
Les décisions appliquées ici sont documentées dans checks.py et docs/journal-methode.md :
- match en double dans le calendrier : exclu (on garde la première occurrence) ;
- joueur en double sur une feuille : exclu (première ligne gardée) ;
- minute hors du match : corrigée (ramenée dans [0, durée]) ;
- match joué sans feuille : gardé dans le calendrier, absent des calculs de minutes (signalé).
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from .config import Config
from .minutes import Evenement, calculer_temps_de_jeu

SCHEMA = """
CREATE TABLE meta (cle TEXT PRIMARY KEY, valeur TEXT);
CREATE TABLE stg_matchs (
  ma_no INTEGER, date TEXT, heure TEXT, equipe_id TEXT, competition_id TEXT,
  competition_nom TEXT, competition_type TEXT, domicile INTEGER, adversaire TEXT,
  buts_pour INTEGER, buts_contre INTEGER, statut TEXT, joue INTEGER, prolongation INTEGER,
  tirs_au_but INTEGER, slug TEXT);
CREATE TABLE stg_feuilles (ma_no INTEGER, match_arrete INTEGER, url TEXT, collecte_le TEXT);
CREATE TABLE stg_composition (ma_no INTEGER, joueur_id TEXT, maillot INTEGER, role TEXT);
CREATE TABLE stg_evenements (
  ma_no INTEGER, seq INTEGER, minute INTEGER, minute_add INTEGER, type TEXT, camp TEXT,
  joueur_id TEXT, joueur2_id TEXT);
CREATE TABLE stg_anomalies (ma_no INTEGER, code TEXT, minute INTEGER, joueur_id TEXT, message TEXT);

CREATE TABLE joueurs (joueur_id TEXT PRIMARY KEY, nom TEXT NOT NULL);
CREATE TABLE matchs (
  ma_no INTEGER PRIMARY KEY, date TEXT NOT NULL, heure TEXT, equipe TEXT NOT NULL,
  niveau INTEGER NOT NULL, competition_id TEXT, competition_nom TEXT, competition_type TEXT,
  domicile INTEGER, adversaire TEXT, buts_pour INTEGER, buts_contre INTEGER, statut TEXT,
  joue INTEGER, prolongation INTEGER, tirs_au_but INTEGER, duree INTEGER NOT NULL,
  feuille INTEGER NOT NULL, url TEXT);
CREATE TABLE participations (
  ma_no INTEGER NOT NULL, joueur_id TEXT NOT NULL, maillot INTEGER, role TEXT NOT NULL,
  participe INTEGER NOT NULL, minutes INTEGER NOT NULL, entree INTEGER, sortie INTEGER,
  buts INTEGER NOT NULL, cj INTEGER NOT NULL, cr INTEGER NOT NULL, cb INTEGER NOT NULL,
  intervalles TEXT NOT NULL,
  PRIMARY KEY (ma_no, joueur_id));
CREATE TABLE evenements (
  ma_no INTEGER, minute INTEGER, minute_add INTEGER, type TEXT, camp TEXT,
  joueur_id TEXT, joueur2_id TEXT);
"""

TYPES_COMPETITION = {"Championnat": "Championnat", "Coupe": "Coupe", "Autre": "Amical"}


# --------------------------------------------------------------------------- pseudonymes
def charger_sel(path: Path) -> str:
    """Sel secret local servant à pseudonymiser l'identifiant FFF des joueurs."""
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    sel = secrets.token_hex(16)
    path.write_text(sel, encoding="utf-8")
    return sel


def pseudonyme(in_no: str, sel: str) -> str:
    return "J" + hashlib.sha256(f"{sel}:{in_no}".encode()).hexdigest()[:10]


def nom_affiche(prenom: str, nom: str) -> str:
    """« JEAN-PIERRE » + « D » -> « Jean-Pierre D. » (jamais le nom complet)."""
    p = "-".join(x.capitalize() for x in (prenom or "").strip().lower().split("-"))
    p = " ".join(w[:1].upper() + w[1:] for w in p.split(" "))
    initiale = (nom or "").strip()[:1].upper()
    return f"{p} {initiale}." if initiale else p or "?"


# --------------------------------------------------------------------------- chargement brut
def lire_brut(raw_dir: Path) -> tuple[list[dict], dict[int, dict], dict]:
    cal_path = raw_dir / "calendrier.json"
    if not cal_path.exists():
        raise FileNotFoundError(
            f"{cal_path} introuvable : lancez d'abord `uv run tempsdejeu update` "
            "(ou `tempsdejeu demo`)."
        )
    calendrier = json.loads(cal_path.read_text(encoding="utf-8"))
    details: dict[int, dict] = {}
    for f in sorted((raw_dir / "matchs").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        details[int(d["maNo"])] = d
    meta_path = raw_dir / "collecte.json"
    collecte = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return calendrier, details, collecte


def _cote_club(entree: dict, ids: set[str]) -> str | None:
    for cote in ("recevant", "visiteur"):
        if entree[cote]["equipeId"] in ids:
            return cote
    return None


def construire_base(
    cfg: Config, raw_dir: Path, db_path: Path, sel: str, date_ref: str
) -> sqlite3.Connection:
    calendrier, details, collecte = lire_brut(raw_dir)
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)

    ids = {e.id for e in cfg.equipes}
    noms: dict[str, str] = {}

    def pid(personne: dict | None) -> str | None:
        if not personne or not personne.get("inNo"):
            return None
        j = pseudonyme(personne["inNo"], sel)
        noms.setdefault(j, nom_affiche(personne.get("prenom", ""), personne.get("nom", "")))
        return j

    # ---- tables de travail
    for e in calendrier:
        cote = _cote_club(e, ids)
        if cote is None:
            continue
        autre = "visiteur" if cote == "recevant" else "recevant"
        dt = datetime.fromisoformat(e["date"])
        con.execute(
            "INSERT INTO stg_matchs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                e["maNo"],
                dt.date().isoformat(),
                dt.strftime("%H:%M"),
                e[cote]["equipeId"],
                e["competition"]["cpNo"],
                e["competition"]["nom"],
                TYPES_COMPETITION.get(e["competition"]["type"], "Amical"),
                int(cote == "recevant"),
                e[autre]["nomAbr"],
                e[cote]["buts"],
                e[autre]["buts"],
                e["statut"],
                int(e["joue"]),
                int(e.get("prolongation", False)),
                int(e.get("tirsAuBut", False)),
                e["slug"],
            ),
        )

    for ma_no, d in details.items():
        cote = d.get("coteClub")
        if cote is None:
            continue
        compo = d[cote].get("composition") or []
        if not compo:
            continue
        con.execute(
            "INSERT INTO stg_feuilles VALUES (?,?,?,?)",
            (
                ma_no,
                int(d.get("matchArrete", False)),
                d.get("source", {}).get("url"),
                d.get("source", {}).get("collecte_le"),
            ),
        )
        for c in compo:
            con.execute(
                "INSERT INTO stg_composition VALUES (?,?,?,?)",
                (ma_no, pid(c), c.get("maillot"), c.get("type")),
            )
        for seq, ev in enumerate(d.get("momentsForts") or []):
            camp = "club" if ev.get("clubType") == cote else "adversaire"
            con.execute(
                "INSERT INTO stg_evenements VALUES (?,?,?,?,?,?,?,?)",
                (
                    ma_no,
                    seq,
                    ev.get("minute"),
                    ev.get("minuteProlongation"),
                    ev.get("type"),
                    camp,
                    pid(ev.get("joueur")),
                    pid(ev.get("remplacant")),
                ),
            )

    # ---- tables finales
    equipe_par_id = {e.id: e for e in cfg.equipes}
    feuilles = {r["ma_no"] for r in con.execute("SELECT DISTINCT ma_no FROM stg_feuilles")}
    vus: set[int] = set()
    for r in con.execute("SELECT * FROM stg_matchs ORDER BY rowid").fetchall():
        if r["ma_no"] in vus:  # doublon : exclu
            continue
        vus.add(r["ma_no"])
        eq = equipe_par_id[r["equipe_id"]]
        duree = cfg.regles.duree_match + (cfg.regles.duree_prolongation if r["prolongation"] else 0)
        con.execute(
            "INSERT INTO matchs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                r["ma_no"],
                r["date"],
                r["heure"],
                eq.code,
                eq.niveau,
                r["competition_id"],
                r["competition_nom"],
                r["competition_type"],
                r["domicile"],
                r["adversaire"],
                r["buts_pour"],
                r["buts_contre"],
                r["statut"],
                r["joue"],
                r["prolongation"],
                r["tirs_au_but"],
                duree,
                int(r["ma_no"] in feuilles),
                f"{cfg.site}/competition/match/{r['slug']}",
            ),
        )

    for ma_no in sorted(feuilles & vus):
        duree = con.execute("SELECT duree FROM matchs WHERE ma_no=?", (ma_no,)).fetchone()[0]
        compo: dict[str, sqlite3.Row] = {}
        for c in con.execute(
            "SELECT * FROM stg_composition WHERE ma_no=? ORDER BY rowid", (ma_no,)
        ):
            if c["joueur_id"] and c["joueur_id"] not in compo:  # doublon : exclu
                compo[c["joueur_id"]] = c
        evs = con.execute(
            "SELECT * FROM stg_evenements WHERE ma_no=? ORDER BY seq", (ma_no,)
        ).fetchall()
        club = [e for e in evs if e["camp"] == "club"]
        temps = calculer_temps_de_jeu(
            [j for j, c in compo.items() if c["role"] == "titulaire"],
            [j for j, c in compo.items() if c["role"] != "titulaire"],
            [Evenement(e["minute"] or 0, e["type"], e["joueur_id"], e["joueur2_id"]) for e in club],
            duree=duree,
            carton_blanc_minutes=cfg.regles.carton_blanc_minutes,
        )
        for a in temps.anomalies:
            con.execute(
                "INSERT INTO stg_anomalies VALUES (?,?,?,?,?)",
                (ma_no, a.code, a.minute, a.joueur, a.message),
            )

        def compte(j: str, t: str, evs: list = club) -> int:
            return sum(1 for e in evs if e["type"] == t and e["joueur_id"] == j)

        for j, c in compo.items():
            con.execute(
                "INSERT INTO participations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    ma_no,
                    j,
                    c["maillot"],
                    "titulaire" if c["role"] == "titulaire" else "remplacant",
                    int(j in temps.participe),
                    temps.minutes.get(j, 0),
                    temps.entree.get(j),
                    temps.sortie.get(j),
                    compte(j, "but"),
                    compte(j, "carton-jaune"),
                    compte(j, "carton-rouge"),
                    compte(j, "carton-blanc"),
                    json.dumps(temps.intervalles.get(j, [])),
                ),
            )
        for e in evs:
            m = max(0, min(e["minute"] or 0, duree))  # minute hors match : corrigée
            con.execute(
                "INSERT INTO evenements VALUES (?,?,?,?,?,?,?)",
                (ma_no, m, e["minute_add"], e["type"], e["camp"], e["joueur_id"], e["joueur2_id"]),
            )

    con.executemany("INSERT INTO joueurs VALUES (?,?)", sorted(noms.items()))
    meta = {
        "date_reference": date_ref,
        "derniere_collecte": collecte.get("derniere_collecte", ""),
        "erreurs_collecte": json.dumps(collecte.get("erreurs", []), ensure_ascii=False),
        "fichiers_feuilles": str(len(details)),
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
    con.commit()
    return con
