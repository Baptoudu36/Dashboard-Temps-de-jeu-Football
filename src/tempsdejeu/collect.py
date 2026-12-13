"""Collecte automatique des matchs et des feuilles de match publiques sur epreuves.fff.fr.

Pourquoi un vrai navigateur ? Le site FFF n'a pas d'API ouverte et refuse les clients
« robots » (réponse 403). Un Google Chrome piloté par Playwright, avec une fenêtre visible,
consulte les pages comme un visiteur. La liste des matchs est lue en parcourant le calendrier
mois par mois ; le détail d'un match est lu dans le JSON que la page embarque (balise ng-state).

Limites assumées (voir docs/fiche-produit.md) : les CGU de la FFF n'autorisent pas la
réutilisation de ses données sans accord ; la collecte est volontairement lente (une page
toutes les 2,5 s) et incrémentale (une feuille déjà récupérée n'est pas redemandée).

Minimisation (RGPD) : on ne conserve que ce qui sert au produit. Les compositions et les noms
des joueurs adverses, les noms des arbitres et les données du stade ne sont jamais enregistrés.
"""

from __future__ import annotations

import contextlib
import json
import re
import sys
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import RAW_DIR, Config

NG_STATE = re.compile(r'<script id="ng-state" type="application/json">(.*?)</script>', re.S)
REFRESH_JOURS = 10  # une feuille d'un match récent est relue (buteurs parfois saisis en retard)


class CollecteError(RuntimeError):
    pass


def log(msg: str) -> None:
    print(f"[collecte] {msg}", file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- minimisation
def _club(side: dict) -> dict:
    club = side.get("club") or {}
    equipe = side.get("equipe") or {}
    return {
        "clNo": str(club.get("clNo", "")),
        "nomAbr": club.get("nomAbr", ""),
        "equipeId": equipe.get("id", ""),
        "buts": side.get("buts"),
        "tirBut": side.get("tirBut"),
        "forfaitGene": side.get("forfaitGene", False),
    }


def _competition(df: dict) -> dict:
    comp = (df.get("competition") or {}).get("donneesFormatees") or {}
    return {
        "cpNo": str(comp.get("cpNo", "")),
        "nom": comp.get("nom", ""),
        "type": comp.get("type", ""),
        "niveau": comp.get("niveau", ""),
    }


def minimiser_liste(m: dict) -> dict:
    """Réduit une entrée de la liste des matchs aux champs utiles."""
    df = m.get("donneesFormatees", m)
    return {
        "maNo": int(df["maNo"]),
        "date": df.get("date"),
        "slug": df.get("slug", ""),
        "statut": df.get("maStatutLib", ""),
        "joue": bool(df.get("joue", False)),
        "prolongation": bool(df.get("prolongation", False)),
        "tirsAuBut": bool(df.get("tirsAuBut", False)),
        "competition": _competition(df),
        "journee": (df.get("journee") or {}).get("pjNo"),
        "recevant": _club(df.get("recevant") or {}),
        "visiteur": _club(df.get("visiteur") or {}),
    }


def _personne(p: dict | None) -> dict | None:
    if not isinstance(p, dict):
        return None
    return {"inNo": p.get("inNo"), "prenom": p.get("prenom", ""), "nom": p.get("nom", "")}


def minimiser_detail(df: dict, cl_no: str) -> dict:
    """Réduit le détail d'un match : seule l'équipe du club garde ses joueurs."""
    out = minimiser_liste(df)
    out.update(
        {
            "fmiNo": df.get("fmiNo"),
            "matchArrete": bool(df.get("matchArrete", False)),
            "matchNonJoue": bool(df.get("matchNonJoue", False)),
        }
    )
    cote_club = None
    for cote in ("recevant", "visiteur"):
        side = df.get(cote) or {}
        if str((side.get("club") or {}).get("clNo", "")) == cl_no:
            cote_club = cote
            out[cote]["composition"] = [
                {
                    **_personne(c),
                    "maillot": c.get("maillot"),
                    "type": c.get("type", ""),
                }
                for c in side.get("composition") or []
            ]
    evenements = []
    for ev in df.get("momentsForts") or []:
        notre = ev.get("clubType") == cote_club
        evenements.append(
            {
                "minute": ev.get("minute"),
                "minuteProlongation": ev.get("minuteProlongation"),
                "type": ev.get("type", ""),
                "clubType": ev.get("clubType", ""),
                # identité des joueurs adverses jamais conservée
                "joueur": _personne(ev.get("joueur")) if notre else None,
                "remplacant": _personne(ev.get("remplacant")) if notre else None,
            }
        )
    out["momentsForts"] = evenements
    out["coteClub"] = cote_club
    return out


# --------------------------------------------------------------------------- navigateur
def _ng_state(html: str) -> dict:
    m = NG_STATE.search(html)
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return {}


def _ecrire_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def _a_rafraichir(entree: dict, dossier: Path, refresh: bool, aujourd_hui: date) -> bool:
    if not entree["joue"]:
        return False
    fichier = dossier / f"{entree['maNo']}.json"
    if refresh or not fichier.exists():
        return True
    jour = datetime.fromisoformat(entree["date"]).date()
    return (aujourd_hui - jour) <= timedelta(days=REFRESH_JOURS)


def collecter(cfg: Config, raw_dir: Path = RAW_DIR, refresh: bool = False) -> dict:
    """Met à jour data/raw/calendrier.json et data/raw/matchs/<maNo>.json."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover
        raise CollecteError("Playwright n'est pas installé : lancez `uv sync`.") from exc

    debut = time.monotonic()
    raw_dir.mkdir(parents=True, exist_ok=True)
    dossier_matchs = raw_dir / "matchs"
    calendrier: dict[int, dict] = {}
    fichier_cal = raw_dir / "calendrier.json"
    if fichier_cal.exists():
        for e in json.loads(fichier_cal.read_text(encoding="utf-8")):
            calendrier[e["maNo"]] = e

    nouveaux: dict[int, dict] = {}
    erreurs: list[str] = []

    def garder(membres: list[dict]) -> None:
        for m in membres:
            try:
                e = minimiser_liste(m)
            except (KeyError, TypeError, ValueError):
                continue
            ids = {e["recevant"]["equipeId"], e["visiteur"]["equipeId"]}
            if ids & {eq.id for eq in cfg.equipes}:
                nouveaux[e["maNo"]] = e

    with sync_playwright() as p:
        options: dict[str, Any] = {"headless": False, "args": ["--window-size=1000,760"]}
        if cfg.navigateur == "chrome":
            options["channel"] = "chrome"
        navigateur = p.chromium.launch(**options)
        page = navigateur.new_page(locale="fr-FR")

        def sur_reponse(r: Any) -> None:
            if "/api/data/matches?" in r.url and r.status == 200:
                with contextlib.suppress(Exception):  # réponse non JSON : ignorée
                    garder(r.json().get("hydra:member", []))

        page.on("response", sur_reponse)

        # 1. Calendrier de chaque équipe, mois par mois
        for eq in cfg.equipes:
            url = f"{cfg.site}/competition/club/{cfg.slug}/equipe/{eq.id}/resultat-calendrier"
            log(f"{eq.code} : calendrier")
            rep = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            if rep is None or rep.status != 200:
                raise CollecteError(
                    f"Le site FFF a refusé la page {url} (statut {rep.status if rep else '?'})."
                )
            page.wait_for_timeout(1500)
            etat = _ng_state(page.content())
            nb_mois = 12
            for cle, val in etat.items():
                corps = val.get("body") if isinstance(val, dict) else None
                if not isinstance(corps, dict):
                    continue
                if "/api/data/matches?" in cle:
                    garder(corps.get("hydra:member", []))
                elif cle.endswith("/mois"):
                    nb_mois = len(corps.get("hydra:member", [])) or nb_mois
            for sens in ("navigation précédente", "navigation suivante"):
                for _ in range(nb_mois):
                    bouton = page.get_by_role("button", name=sens).first
                    if bouton.count() == 0 or not bouton.is_enabled():
                        break
                    bouton.click()
                    page.wait_for_timeout(900)
            time.sleep(cfg.pause_secondes)

        if not nouveaux:
            raise CollecteError("Aucun match trouvé : la structure du site FFF a peut-être changé.")
        calendrier.update(nouveaux)
        liste = sorted(calendrier.values(), key=lambda e: (e["date"] or "", e["maNo"]))
        _ecrire_json(fichier_cal, liste)
        log(f"{len(nouveaux)} matchs listés")

        # 2. Feuilles de match des matchs joués (incrémental)
        aujourd_hui = date.today()
        a_lire = [e for e in liste if _a_rafraichir(e, dossier_matchs, refresh, aujourd_hui)]
        log(f"{len(a_lire)} feuille(s) de match à lire")
        for i, e in enumerate(a_lire, 1):
            url = f"{cfg.site}/competition/match/{e['slug']}"
            try:
                rep = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                if rep is None or rep.status != 200:
                    raise CollecteError(f"statut {rep.status if rep else '?'}")
                etat = _ng_state(page.content())
                cle = f"analog_GET|/api/data/matches/{e['maNo']}"
                df = ((etat.get(cle) or {}).get("body") or {}).get("donneesFormatees")
                if not df:
                    raise CollecteError("détail du match absent de la page")
                detail = minimiser_detail(df, cfg.cl_no)
                detail["source"] = {
                    "url": url,
                    "collecte_le": datetime.now(UTC).isoformat(timespec="seconds"),
                }
                _ecrire_json(dossier_matchs / f"{e['maNo']}.json", detail)
                log(f"  {i}/{len(a_lire)} {e['maNo']} ok")
            except Exception as exc:  # noqa: BLE001 - une feuille en erreur n'arrête pas tout
                erreurs.append(f"{e['maNo']}: {exc}")
                log(f"  {i}/{len(a_lire)} {e['maNo']} ERREUR {exc}")
            time.sleep(cfg.pause_secondes)
        navigateur.close()

    bilan = {
        "derniere_collecte": datetime.now(UTC).isoformat(timespec="seconds"),
        "matchs_listes": len(liste),
        "feuilles_lues": len(a_lire) - len(erreurs),
        "erreurs": erreurs,
        "duree_secondes": round(time.monotonic() - debut),
    }
    _ecrire_json(raw_dir / "collecte.json", bilan)
    return bilan
