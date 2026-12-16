"""Lecture de la configuration (config/club.toml et config/local.toml facultatif).

- `config/club.toml` (versionné) : règles, groupes, couleurs, et l'identité du club **fictif**
  de la démonstration (« FC STAPS »).
- `config/local.toml` (jamais versionné) : l'identité du **vrai** club (nom, numéros FFF,
  identifiants d'équipes, logo), le dossier partagé et les notifications. Elle n'est lue que
  par les commandes réelles (`update`, `collect`, `build`) : la démo et les tests ne la voient
  jamais, si bien qu'aucun vrai club ne peut apparaître dans le dépôt ou la démo publiée.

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


IDENTITE_CLUB = ("nom", "nom_complet", "cl_no", "affiliation", "slug")


class IdentiteManquante(ValueError):
    """La configuration locale ne contient pas l'identité du vrai club."""


def _identite_reelle(raw: dict, local: dict) -> tuple[dict, list[dict]]:
    """Remplace l'identité fictive par celle de config/local.toml (club et équipes)."""
    club_local = local.get("club", {})
    manquants = [k for k in IDENTITE_CLUB if not str(club_local.get(k, "")).strip()]
    equipes_locales = {e.get("code"): e for e in local.get("equipes", [])}
    codes = [e["code"] for e in raw["equipes"]]
    sans_id = [c for c in codes if not str(equipes_locales.get(c, {}).get("id", "")).strip()]
    if manquants or sans_id:
        raise IdentiteManquante(
            "identité du vrai club absente de config/local.toml "
            f"(club : {', '.join(manquants) or 'complet'} ; "
            f"identifiant d'équipe : {', '.join(sans_id) or 'complet'}). "
            "Copiez config/local.example.toml en config/local.toml et remplissez-le."
        )
    club = {**raw["club"], **club_local}
    equipes = [{**e, **equipes_locales[e["code"]]} for e in raw["equipes"]]
    return club, equipes


def load_config(
    path: Path | None = None, local_path: Path | None = None, reel: bool = False
) -> Config:
    """Configuration de la démo (par défaut) ou du vrai club (`reel=True`)."""
    path = path or CONFIG_DIR / "club.toml"
    local_path = local_path or CONFIG_DIR / "local.toml"
    with path.open("rb") as f:
        raw = tomllib.load(f)
    local: dict = {}
    if local_path.exists():
        with local_path.open("rb") as f:
            local = tomllib.load(f)

    club, equipes_brutes = _identite_reelle(raw, local) if reel else (raw["club"], raw["equipes"])
    equipes = tuple(sorted((Equipe(**e) for e in equipes_brutes), key=lambda e: e.niveau))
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
