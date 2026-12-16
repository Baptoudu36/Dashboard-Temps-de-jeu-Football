"""Point d'entrée unique : `uv run tempsdejeu <commande>`.

Commandes :
  demo     saison fictive du « FC STAPS » -> output/demo/ (aucun navigateur, aucune donnée
           personnelle, aucun vrai club)
  update   collecte FFF + construction -> output/ (vrai club, identité lue dans config/local.toml)
  collect  collecte seule
  build    construction seule à partir de data/raw
Conventions : le rapport qualité va sur la sortie standard, les messages sur l'erreur standard ;
code de sortie 0, ou 1 avec --strict si un contrôle détecte un défaut (2 en cas d'erreur).
"""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
from datetime import UTC, date, datetime
from pathlib import Path

from .checks import executer_controles, rapport_markdown
from .config import DATA_DIR, OUTPUT_DIR, RAW_DIR, Config, IdentiteManquante, load_config
from .dashboard import construire_payload, ecrire_csv_joueurs, ecrire_dashboard
from .pipeline import charger_sel, construire_base
from .rules import toutes_les_alertes
from .synthetic import DATE_COLLECTE_DEMO, DATE_REFERENCE_DEMO, ecrire_saison, generer_saison


def info(msg: str) -> None:
    print(f"[tempsdejeu] {msg}", file=sys.stderr, flush=True)


def construire(
    cfg: Config,
    raw_dir: Path,
    out_dir: Path,
    mode: str,
    date_ref: str,
    genere_le: str,
    sel: str,
    quiet: bool,
) -> list:
    db = out_dir / ("demo.sqlite" if mode == "demo" else "tempsdejeu.sqlite")
    con = construire_base(cfg, raw_dir, db, sel, date_ref)
    resultats = executer_controles(con, cfg, date_ref)
    alertes = toutes_les_alertes(con, cfg, date_ref)
    payload = construire_payload(con, cfg, mode, date_ref, genere_le, resultats, alertes)
    titre = "Rapport qualité · démo (données fictives)" if mode == "demo" else "Rapport qualité"
    rapport = rapport_markdown(resultats, titre, date_ref)
    (out_dir / "rapport-qualite.md").write_text(rapport, encoding="utf-8")
    page = out_dir / ("index.html" if mode == "demo" else "dashboard-coachs.html")
    ecrire_dashboard(payload, page, cfg, "coachs")
    page_joueurs = out_dir / ("joueurs.html" if mode == "demo" else "dashboard-joueurs.html")
    ecrire_dashboard(payload, page_joueurs, cfg, "joueurs")
    ecrire_csv_joueurs(con, out_dir / "joueurs.csv", cfg)
    con.close()
    info(f"tableau de bord coachs : {page}")
    info(f"tableau de bord joueurs : {page_joueurs}")
    if not quiet:
        print(rapport)
    return resultats


def cmd_demo(args: argparse.Namespace, cfg: Config) -> list:
    out = OUTPUT_DIR / "demo"
    raw = out / "raw"
    calendrier, details = generer_saison(cfg, defauts=not args.sans_defauts)
    ecrire_saison(raw, calendrier, details)
    info(f"saison fictive : {len(calendrier)} matchs, {len(details)} feuilles")
    return construire(
        cfg, raw, out, "demo", DATE_REFERENCE_DEMO, DATE_COLLECTE_DEMO, "demo", args.quiet
    )


def cmd_collect(args: argparse.Namespace, cfg: Config) -> dict:
    from .collect import collecter

    bilan = collecter(cfg, RAW_DIR, refresh=args.refresh)
    info(
        f"collecte : {bilan['matchs_listes']} matchs, {bilan['feuilles_lues']} feuilles lues, "
        f"{len(bilan['erreurs'])} erreur(s), {bilan['duree_secondes']} s"
    )
    return bilan


def cmd_build(args: argparse.Namespace, cfg: Config) -> list:
    sel = charger_sel(DATA_DIR / ".sel")
    resultats = construire(
        cfg,
        RAW_DIR,
        OUTPUT_DIR,
        "coachs",
        date.today().isoformat(),
        datetime.now(UTC).isoformat(timespec="seconds"),
        sel,
        args.quiet,
    )
    if cfg.dossier_partage:
        dest = Path(cfg.dossier_partage).expanduser()
        if dest.is_dir():
            shutil.copy2(OUTPUT_DIR / "dashboard-coachs.html", dest / "temps-de-jeu-coachs.html")
            shutil.copy2(OUTPUT_DIR / "dashboard-joueurs.html", dest / "temps-de-jeu-joueurs.html")
            info(f"copié dans {dest}")
        else:
            info(f"dossier de partage introuvable : {dest}")
    return resultats


def notifier(cfg: Config, message: str) -> None:
    if cfg.notification and platform.system() == "Darwin":
        subprocess.run(
            [
                "osascript",
                "-e",
                f'display notification "{message}" with title "Temps de jeu {cfg.club_nom}"',
            ],
            check=False,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tempsdejeu", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="commande", required=True)
    for nom, aide in (
        ("demo", "saison fictive (démonstration, tests, relance)"),
        ("update", "collecte FFF puis construction (version coachs)"),
        ("collect", "collecte FFF seule"),
        ("build", "construction seule"),
    ):
        p = sub.add_parser(nom, help=aide)
        p.add_argument("--strict", action="store_true", help="code 1 si un contrôle échoue")
        p.add_argument("--quiet", action="store_true", help="ne pas afficher le rapport")
        if nom in ("update", "collect"):
            p.add_argument("--refresh", action="store_true", help="relire toutes les feuilles")
        if nom == "demo":
            p.add_argument(
                "--sans-defauts",
                action="store_true",
                help="saison fictive propre, sans défauts injectés",
            )
    args = parser.parse_args(argv)
    # Console Windows (cp1252) : forcer l'UTF-8 pour les accents et les pictogrammes du rapport.
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    try:
        cfg = load_config(reel=args.commande != "demo")
    except IdentiteManquante as exc:
        info(f"ERREUR : {exc}")
        return 2

    try:
        if args.commande == "demo":
            resultats = cmd_demo(args, cfg)
        elif args.commande == "collect":
            cmd_collect(args, cfg)
            return 0
        elif args.commande == "build":
            resultats = cmd_build(args, cfg)
        else:
            bilan = cmd_collect(args, cfg)
            resultats = cmd_build(args, cfg)
            ko = sum(1 for r in resultats if not r.ok)
            notifier(
                cfg,
                f"Mise à jour faite : {bilan['feuilles_lues']} feuille(s) lue(s), "
                f"{ko} contrôle(s) à regarder.",
            )
    except Exception as exc:  # noqa: BLE001 - message lisible pour l'utilisateur
        info(f"ERREUR : {exc}")
        notifier(cfg, f"Échec de la mise à jour : {exc}")
        return 2

    if args.strict and any(not r.ok for r in resultats):
        info("mode strict : au moins un contrôle a détecté un défaut")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
