"""Construction du tableau de bord : un seul fichier HTML autonome (données incluses).

Il s'ouvre hors ligne, sur ordinateur comme sur téléphone, et peut être envoyé tel quel
aux coachs. Aucune bibliothèque externe, aucun appel réseau.
"""

from __future__ import annotations

import base64
import csv
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import __version__
from .checks import Resultat
from .config import ROOT, Config

TEMPLATES = Path(__file__).parent / "templates"
CODES_EVT = {
    "but": "B",
    "carton-jaune": "J",
    "carton-rouge": "R",
    "carton-blanc": "W",
    "remplacement": "S",
}


def construire_payload(
    con: sqlite3.Connection,
    cfg: Config,
    mode: str,
    date_ref: str,
    genere_le: str,
    resultats: list[Resultat],
    alertes: dict,
) -> dict:
    meta = dict(con.execute("SELECT cle, valeur FROM meta").fetchall())
    joueurs = con.execute("SELECT joueur_id, nom FROM joueurs ORDER BY nom, joueur_id").fetchall()
    idx = {j["joueur_id"]: i for i, j in enumerate(joueurs)}
    matchs = con.execute("SELECT * FROM matchs ORDER BY date, heure, ma_no").fetchall()
    midx = {m["ma_no"]: i for i, m in enumerate(matchs)}

    evts: dict[int, list] = {}
    for e in con.execute("SELECT * FROM evenements ORDER BY ma_no, minute"):
        evts.setdefault(e["ma_no"], []).append(
            [
                e["minute"],
                CODES_EVT.get(e["type"], "?"),
                1 if e["camp"] == "club" else 0,
                idx.get(e["joueur_id"], -1),
                idx.get(e["joueur2_id"], -1),
            ]
        )

    def lier(obj):  # remplace les identifiants de joueurs par leur index
        if isinstance(obj, dict):
            return {k: (idx.get(v, -1) if k == "joueur" else lier(v)) for k, v in obj.items()}
        if isinstance(obj, list):
            return [lier(x) for x in obj]
        return obj

    def exemples(r: Resultat) -> list[dict]:
        out = []
        for ex in r.exemples:
            ex = dict(ex)
            if "joueur_id" in ex:
                ex["joueur"] = idx.get(ex.pop("joueur_id"), -1)
            if "ma_no" in ex:
                ex["match"] = midx.get(ex.pop("ma_no"), -1)
            out.append(ex)
        return out

    return {
        "meta": {
            "club": cfg.club_nom,
            "club_complet": cfg.club_nom_complet,
            "saison": cfg.saison,
            "mode": mode,
            "demo": mode == "demo",
            "date_reference": date_ref,
            "genere_le": genere_le,
            "derniere_collecte": meta.get("derniere_collecte", ""),
            "version": __version__,
            "regles": asdict(cfg.regles),
        },
        "equipes": [
            {
                "code": e.code,
                "nom": e.nom,
                "court": e.court or e.code,
                "niveau": e.niveau,
                "championnat": e.championnat,
                "couleur": e.couleur,
            }
            for e in cfg.equipes
        ],
        "joueurs": [j["nom"] for j in joueurs],
        "matchs": [
            {
                "d": m["date"],
                "h": m["heure"],
                "eq": m["equipe"],
                "ct": m["competition_type"],
                "cn": m["competition_nom"],
                "dom": m["domicile"],
                "adv": m["adversaire"],
                "bp": m["buts_pour"],
                "bc": m["buts_contre"],
                "st": m["statut"],
                "j": m["joue"],
                "du": m["duree"],
                "f": m["feuille"],
                "url": m["url"] if mode == "coachs" else "",
                "ev": evts.get(m["ma_no"], []),
            }
            for m in matchs
        ],
        "p": [
            [
                midx[p["ma_no"]],
                idx[p["joueur_id"]],
                p["maillot"],
                int(p["role"] == "titulaire"),
                p["participe"],
                p["minutes"],
                p["buts"],
                p["cj"],
                p["cr"],
                p["cb"],
                json.loads(p["intervalles"]),
            ]
            for p in con.execute("SELECT * FROM participations ORDER BY ma_no, maillot")
        ],
        "alertes": lier(alertes),
        "qualite": [
            {**{k: v for k, v in asdict(r).items() if k != "exemples"}, "exemples": exemples(r)}
            for r in resultats
        ],
    }


def _logo_data_uri(cfg: Config) -> str:
    """Écusson du club intégré au fichier HTML (aucun appel réseau à l'ouverture)."""
    if not cfg.logo:
        return ""
    chemin = ROOT / cfg.logo
    if not chemin.is_file():
        return ""
    mime = "image/png" if chemin.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(chemin.read_bytes()).decode()


def payload_joueurs(payload: dict) -> dict:
    """Version joueurs : sans les informations réservées aux coachs.

    Restent les matchs, les compositions et le statut de suspension (public, et utile au
    joueur concerné). Sont retirés : règles de participation, sous-utilisation, charge et
    contrôles qualité.
    """
    p = dict(payload)
    p["alertes"] = {"cartons": payload["alertes"].get("cartons", [])}
    p["qualite"] = []
    p["meta"] = {**payload["meta"], "vue": "joueurs"}
    return p


def ecrire_dashboard(payload: dict, chemin: Path, cfg: Config, vue: str = "coachs") -> Path:
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    if vue == "joueurs":
        payload = payload_joueurs(payload)
    else:
        payload = {**payload, "meta": {**payload["meta"], "vue": "coachs"}}
    donnees = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = env.get_template(f"{vue}.html.j2").render(
        meta=payload["meta"],
        equipes=payload["equipes"],
        donnees=donnees,
        logo=_logo_data_uri(cfg),
        style=(TEMPLATES / "_style.css").read_text(encoding="utf-8"),
        core=(TEMPLATES / "_core.js").read_text(encoding="utf-8"),
    )
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(html, encoding="utf-8")
    return chemin


def ecrire_csv_joueurs(con: sqlite3.Connection, chemin: Path, cfg: Config | None = None) -> Path:
    """Tableau récapitulatif par joueur et par groupe (séparateur « ; », lisible par Excel)."""
    noms = {e.code: e.nom for e in cfg.equipes} if cfg else {}
    lignes = con.execute(
        """SELECT j.nom AS joueur, m.equipe AS groupe,
                  COUNT(*) AS feuilles, SUM(p.participe) AS matchs_joues,
                  SUM(p.role = 'titulaire') AS titularisations,
                  SUM(p.role = 'remplacant' AND p.participe = 1) AS entrees_en_jeu,
                  SUM(p.participe = 0) AS banc_non_utilise, SUM(p.minutes) AS minutes,
                  SUM(p.buts) AS buts, SUM(p.cj) AS cartons_jaunes, SUM(p.cr) AS cartons_rouges,
                  SUM(p.cb) AS cartons_blancs
           FROM participations p JOIN matchs m USING (ma_no) JOIN joueurs j USING (joueur_id)
           GROUP BY p.joueur_id, m.equipe ORDER BY m.equipe, minutes DESC"""
    ).fetchall()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if lignes:
            w.writerow(lignes[0].keys())
        w.writerows((r[0], noms.get(r[1], r[1]), *tuple(r)[2:]) for r in lignes)
    return chemin
