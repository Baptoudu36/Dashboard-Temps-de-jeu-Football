"""Vérifie qu'aucun vrai joueur n'apparaît dans ce qui sort de l'ordinateur (commit, démo).

Compare les noms des joueurs du club présents dans data/raw (local, jamais versionné) avec :
  - les fichiers que git versionnerait (suivis ou non ignorés) ;
  - la démo publiée sur GitHub Pages (output/demo/index.html, joueurs.html, joueurs.csv).
Échec (code 1) si un nom affiché « Prénom N. » réel y figure. Les prénoms seuls sont listés
pour information, masqués (ex. « b*** »), car un prénom courant peut coïncider par hasard.

Avec --historique, parcourt en plus **tous les commits** (indispensable du cours : rien dans
le dépôt ni dans son historique) : échec si un « Prénom N. » ou un « prénom nom » réel figure
dans un fichier d'un commit, ou si un fichier de data/, output/ ou config/local.toml a été commité.
Rien n'est affiché en clair : seulement des comptes et des initiales masquées.

Usage : uv run python scripts/verifier-confidentialite.py [--historique]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from tempsdejeu.pipeline import nom_affiche  # noqa: E402


def joueurs_reels() -> tuple[set[str], set[str]]:
    prenoms, affiches, _ = joueurs_reels_complets()
    return prenoms, affiches


def joueurs_reels_complets() -> tuple[set[str], set[str], set[str]]:
    prenoms, affiches, complets = set(), set(), set()
    for f in (RACINE / "data" / "raw" / "matchs").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for c in d.get(d.get("coteClub", ""), {}).get("composition") or []:
            prenoms.add(c["prenom"].strip().lower())
            affiches.add(nom_affiche(c["prenom"], c["nom"]).lower())
            complets.add(f"{c['prenom'].strip()} {c['nom'].strip()}".lower())
    return prenoms, affiches, complets


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=RACINE, capture_output=True, check=True).stdout


def verifier_historique(affiches: set[str], complets: set[str]) -> int:
    """Compte les problèmes dans tous les commits de toutes les branches et étiquettes."""
    problemes = 0
    chemins = {c for c in git("log", "--all", "--name-only", "--format=").decode().splitlines()}
    for c in sorted(chemins):
        if c.startswith(("data/", "output/")) or c in {"config/local.toml", ".env"}:
            print(f"  ÉCHEC : fichier local commité dans l'historique : {c}")
            problemes += 1
    objets = [
        ligne.split(maxsplit=1)
        for ligne in git("rev-list", "--all", "--objects").decode().splitlines()
    ]
    blobs = [o for o in objets if len(o) == 2]
    for sha, chemin in blobs:
        if git("cat-file", "-t", sha).strip() != b"blob":
            continue
        texte = git("cat-file", "-p", sha).decode("utf-8", errors="ignore").lower()
        trouves = [n for n in affiches | complets if n in texte]
        if trouves:
            print(
                f"  ÉCHEC : {len(trouves)} nom(s) réel(s) dans une version de {chemin} ({sha[:8]})"
            )
            problemes += 1
    print(f"Historique : {len(chemins)} fichiers et {len(blobs)} versions de fichiers parcourus.")
    return problemes


def fichiers_publiables() -> list[Path]:
    sortie = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=RACINE,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    chemins = [RACINE / x for x in sortie.splitlines() if x]
    publies = ("index.html", "joueurs.html", "joueurs.csv")
    chemins += [RACINE / "output" / "demo" / n for n in publies]
    return [p for p in chemins if p.is_file() and p.suffix not in {".png", ".lock"}]


def main() -> int:
    prenoms, affiches, complets = joueurs_reels_complets()
    if not affiches:
        print("Aucune donnée réelle dans data/raw : rien à comparer.")
        return 0
    graves, infos = [], []
    for p in fichiers_publiables():
        texte = p.read_text(encoding="utf-8", errors="ignore").lower()
        rel = p.relative_to(RACINE)
        graves += [(rel, n) for n in affiches if n in texte]
        infos += [
            (rel, n) for n in prenoms if len(n) >= 4 and re.search(rf"\b{re.escape(n)}\b", texte)
        ]
    print(f"{len(affiches)} joueurs réels comparés à {len(fichiers_publiables())} fichiers.")
    for rel, n in sorted(set(infos)):
        print(f"  info : prénom {n[:1]}*** dans {rel}")
    for rel, n in sorted(set(graves)):
        print(f"  ÉCHEC : nom réel {n[:1]}*** dans {rel}")
    print("OK : aucun nom réel." if not graves else f"{len(graves)} nom(s) réel(s) trouvé(s).")
    if "--historique" in sys.argv[1:]:
        problemes = verifier_historique(affiches, complets)
        print(
            "OK : historique propre."
            if not problemes
            else f"{problemes} problème(s) dans l'historique."
        )
        return 1 if graves or problemes else 0
    return 1 if graves else 0


if __name__ == "__main__":
    raise SystemExit(main())
