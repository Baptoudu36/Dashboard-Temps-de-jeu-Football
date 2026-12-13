"""Fixtures partagées : une saison fictive construite une seule fois par session de tests."""

from __future__ import annotations

import pytest

from tempsdejeu.config import load_config
from tempsdejeu.pipeline import construire_base
from tempsdejeu.synthetic import DATE_REFERENCE_DEMO, ecrire_saison, generer_saison


@pytest.fixture(scope="session")
def cfg():
    return load_config()


def _base(cfg, tmp_path_factory, defauts: bool):
    dossier = tmp_path_factory.mktemp("avec_defauts" if defauts else "propre")
    calendrier, details = generer_saison(cfg, defauts=defauts)
    ecrire_saison(dossier / "raw", calendrier, details)
    return construire_base(cfg, dossier / "raw", dossier / "t.sqlite", "test", DATE_REFERENCE_DEMO)


@pytest.fixture(scope="session")
def con_defauts(cfg, tmp_path_factory):
    return _base(cfg, tmp_path_factory, defauts=True)


@pytest.fixture(scope="session")
def con_propre(cfg, tmp_path_factory):
    return _base(cfg, tmp_path_factory, defauts=False)
