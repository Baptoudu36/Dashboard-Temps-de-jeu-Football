"""Lecture de la configuration (config/club.toml et config/local.toml facultatif).

Tous les chemins sont relatifs à la racine du projet, jamais à la machine.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
OUTPUT_DIR = ROOT / "output"
ASSETS_DIR = ROOT / "assets"


@dataclass(frozen=True)
class Equipe:
    code: str
    id: str
    nom: str
    niveau: int
    championnat: str
    couleur: str
    court: str = ""


@dataclass(frozen=True)
class Regles:
    duree_match: int = 90
    duree_prolongation: int = 30
    carton_blanc_minutes: int = 10
    brule_seuil_matchs: int = 10
    brule_alerte_a_partir_de: int = 7
    brule_regle_dernier_match: bool = True
    avertissements_seuil: int = 3
    avertissements_fenetre_matchs: int = 10
    suspension_recente_jours: int = 45
    charge_alerte_matchs_7j: int = 2
    charge_alerte_minutes_7j: int = 150
    sous_utilise_feuilles_28j: int = 3
    sous_utilise_pct: int = 20
    fraicheur_max_jours: int = 8


@dataclass(frozen=True)
class Config:
    club_nom: str
    club_nom_complet: str
    cl_no: str
    affiliation: str
    slug: str
    saison: str
    debut_saison: str
    fin_saison: str
    equipes: tuple[Equipe, ...]
    regles: Regles
    site: str = "https://epreuves.fff.fr"
    navigateur: str = "chrome"
    pause_secondes: float = 2.5
    logo: str = ""
    dossier_partage: str = ""
    notification: bool = False
    extra: dict = field(default_factory=dict)

    def equipe_par_id(self, equipe_id: str) -> Equipe | None:
        return next((e for e in self.equipes if e.id == equipe_id), None)

    def equipe_par_code(self, code: str) -> Equipe | None:
        return next((e for e in self.equipes if e.code == code), None)


def load_config(path: Path | None = None, local_path: Path | None = None) -> Config:
    path = path or CONFIG_DIR / "club.toml"
    local_path = local_path or CONFIG_DIR / "local.toml"
    with path.open("rb") as f:
        raw = tomllib.load(f)
    local: dict = {}
    if local_path.exists():
        with local_path.open("rb") as f:
            local = tomllib.load(f)

    club = raw["club"]
    equipes = tuple(sorted((Equipe(**e) for e in raw["equipes"]), key=lambda e: e.niveau))
    collecte = raw.get("collecte", {})
    return Config(
        club_nom=club["nom"],
        club_nom_complet=club["nom_complet"],
        cl_no=str(club["cl_no"]),
        affiliation=str(club["affiliation"]),
        slug=club["slug"],
        saison=club["saison"],
        debut_saison=club["debut_saison"],
        fin_saison=club["fin_saison"],
        equipes=equipes,
        regles=Regles(**raw.get("regles", {})),
        site=collecte.get("site", "https://epreuves.fff.fr"),
        navigateur=collecte.get("navigateur", "chrome"),
        pause_secondes=float(collecte.get("pause_secondes", 2.5)),
        logo=club.get("logo", ""),
        dossier_partage=local.get("partage", {}).get("dossier", ""),
        notification=bool(local.get("notification", {}).get("active", False)),
    )
