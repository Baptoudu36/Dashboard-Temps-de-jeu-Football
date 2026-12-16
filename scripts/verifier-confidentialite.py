"""Vérifie qu'aucun vrai joueur ni le vrai club n'apparaît dans ce qui sort de l'ordinateur.

1. Vrai club : son identité (config/local.toml, jamais versionnée : nom, numéros FFF,
   identifiants d'équipes, et la liste [confidentialite] mots) ne doit figurer ni dans les
   fichiers versionnables, ni dans la démo publiée, ni (avec --historique) dans aucun commit
   ou message de commit.
2. Vrais joueurs : compare les noms des joueurs présents dans data/raw (local) avec :
  - les fichiers que git versionnerait (suivis ou non ignorés) ;
  - la démo publiée sur GitHub Pages (output/demo/index.html, joueurs.html, joueurs.csv).
Échec (code 1) si un nom affiché « Prénom N. » réel y figure. Les prénoms seuls sont listés
pour information, masqués (ex. « b*** »), car un prénom courant peut coïncider par hasard.

Avec --historique, parcourt en plus **tous les commits** (indispensable du cours : rien dans
le dépôt ni dans son historique) : échec si un « Prénom N. » ou un « prénom nom » réel figure
dans un fichier d'un commit, ou si un fichier de data/, output/ ou config/local.toml a été commité.
Rien n'est affiché en clair : seulement des comptes et des initiales masquées.

Usage : uv run python scripts/verifier-confidentialite.py [--historique]
(les fichiers .png et .lock ne sont pas lus : un écusson réel ne doit jamais être versionné,
il se range dans data/, ignoré par git)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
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


def motifs_club() -> list[tuple[str, re.Pattern]]:
    """Motifs de l'identité du vrai club, lus dans config/local.toml (vide si absent)."""
    chemin = RACINE / "config" / "local.toml"
    if not chemin.is_file():
        return []
    local = tomllib.loads(chemin.read_text(encoding="utf-8"))
    club = local.get("club", {})
    valeurs = [("club", str(club.get(k, ""))) for k in ("nom", "nom_complet", "slug")]
    valeurs += [("numéro", str(club.get(k, ""))) for k in ("cl_no", "affiliation")]
    valeurs += [("équipe", str(e.get("id", ""))) for e in local.get("equipes", [])]
    motifs = [
        (etiquette, re.compile(rf"(?<![0-9a-z]){re.escape(v.strip())}(?![0-9a-z])", re.I))
        for etiquette, v in valeurs
        if len(v.strip()) >= 4
    ]
    # mots libres (commune, département…) : sensibles à la casse, mots entiers
    motifs += [
        ("mot", re.compile(rf"\b{re.escape(m)}\b"))
        for m in local.get("confidentialite", {}).get("mots", [])
        if m.strip()
    ]
    return motifs


def traces_club(texte: str, motifs: list[tuple[str, re.Pattern]]) -> list[str]:
    return sorted({etiquette for etiquette, m in motifs if m.search(texte)})


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=RACINE, capture_output=True, check=True).stdout


def verifier_historique(
    affiches: set[str], complets: set[str], motifs: list[tuple[str, re.Pattern]]
) -> int:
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
    messages = git("log", "--all", "--format=%B").decode("utf-8", errors="ignore")
    if traces := traces_club(messages, motifs):
        print(f"  ÉCHEC : identité du vrai club dans des messages de commit ({', '.join(traces)})")
        problemes += 1
    blobs = [o for o in objets if len(o) == 2]
    for sha, chemin in blobs:
        if git("cat-file", "-t", sha).strip() != b"blob":
            continue
        brut = git("cat-file", "-p", sha).decode("utf-8", errors="ignore")
        if traces := traces_club(brut, motifs):
            print(f"  ÉCHEC : vrai club ({', '.join(traces)}) dans une version de {chemin}")
            problemes += 1
        texte = brut.lower()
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
    motifs = motifs_club()
    if not affiches and not motifs:
        print("Ni données réelles dans data/raw, ni config/local.toml : rien à comparer.")
        return 0
    graves, infos = [], []
    for p in fichiers_publiables():
        brut = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(RACINE)
        graves += [(rel, f"vrai club ({t})") for t in traces_club(brut, motifs)]
        texte = brut.lower()
        graves += [(rel, n) for n in affiches if n in texte]
        infos += [
            (rel, n) for n in prenoms if len(n) >= 4 and re.search(rf"\b{re.escape(n)}\b", texte)
        ]
    print(f"{len(affiches)} joueurs réels comparés à {len(fichiers_publiables())} fichiers.")
    for rel, n in sorted(set(infos)):
        print(f"  info : prénom {n[:1]}*** dans {rel}")
    print(f"Identité du vrai club : {len(motifs)} motif(s) recherché(s).")
    for rel, n in sorted(set(graves)):
        detail = n if n.startswith("vrai club") else f"nom réel {n[:1]}***"
        print(f"  ÉCHEC : {detail} dans {rel}")
    print(
        "OK : aucun vrai joueur, aucun vrai club."
        if not graves
        else f"{len(graves)} trace(s) réelle(s) trouvée(s)."
    )
    if "--historique" in sys.argv[1:]:
        problemes = verifier_historique(affiches, complets, motifs)
        print(
            "OK : historique propre."
            if not problemes
            else f"{problemes} problème(s) dans l'historique."
        )
        return 1 if graves or problemes else 0
    return 1 if graves else 0


if __name__ == "__main__":
    raise SystemExit(main())
