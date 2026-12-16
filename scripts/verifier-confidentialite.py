"""Vérifie qu'aucun vrai joueur n'apparaît dans ce qui sort de l'ordinateur (commit, démo).

Compare les noms des joueurs du club présents dans data/raw (local, jamais versionné) avec :
  - les fichiers que git versionnerait (suivis ou non ignorés) ;
  - la démo publiée sur GitHub Pages (output/demo/index.html, joueurs.html, joueurs.csv).
Échec (code 1) si un nom affiché « Prénom N. » réel y figure. Les prénoms seuls sont listés
pour information, masqués (ex. « b*** »), car un prénom courant peut coïncider par hasard.

Usage : uv run python scripts/verifier-confidentialite.py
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
    prenoms, affiches = set(), set()
    for f in (RACINE / "data" / "raw" / "matchs").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for c in d.get(d.get("coteClub", ""), {}).get("composition") or []:
            prenoms.add(c["prenom"].strip().lower())
            affiches.add(nom_affiche(c["prenom"], c["nom"]).lower())
    return prenoms, affiches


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
    prenoms, affiches = joueurs_reels()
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
    return 1 if graves else 0


if __name__ == "__main__":
    raise SystemExit(main())
