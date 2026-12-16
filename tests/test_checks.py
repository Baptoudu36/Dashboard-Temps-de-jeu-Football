"""Chaque défaut injecté dans la saison fictive doit être détecté ; une saison propre passe tout."""

import pytest

from tempsdejeu.checks import CONTROLES, executer_controles, rapport_markdown
from tempsdejeu.synthetic import DATE_REFERENCE_DEMO

ATTENDUS = {
    "U1": 1,
    "U2": 1,
    "U3": 1,
    "E1": 1,
    "E2": 1,
    "E3": 1,
    "C1": 1,
    "C2": 1,
    "C3": 1,
    "C4": 1,
    "F1": 0,
    "K1": 1,
    "K2": 1,
    "K3": 1,
    "K4": 1,
}


def test_un_controle_par_dimension_au_moins():
    dims = {c.dimension for c in CONTROLES}
    assert dims == {"Exactitude", "Complétude", "Fraîcheur", "Cohérence", "Unicité"}
    assert set(ATTENDUS) == {c.code for c in CONTROLES}


@pytest.mark.parametrize("code,attendu", ATTENDUS.items())
def test_defaut_injecte_detecte(con_defauts, cfg, code, attendu):
    res = {r.code: r for r in executer_controles(con_defauts, cfg, DATE_REFERENCE_DEMO)}
    assert res[code].defauts == attendu, res[code].exemples


def test_saison_propre_sans_defaut(con_propre, cfg):
    ko = [r for r in executer_controles(con_propre, cfg, DATE_REFERENCE_DEMO) if not r.ok]
    assert ko == [], [(r.code, r.exemples) for r in ko]


def test_fraicheur_detecte_une_collecte_ancienne(con_propre, cfg):
    res = {r.code: r for r in executer_controles(con_propre, cfg, "2027-01-15")}
    assert res["F1"].defauts == 1


def test_decisions_appliquees(con_defauts):
    # U1 : le match en double n'apparaît qu'une fois dans la table finale
    doublons = con_defauts.execute(
        "SELECT COUNT(*) FROM (SELECT ma_no FROM matchs GROUP BY ma_no HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    assert doublons == 0
    # E1 : plus aucune minute hors du match dans la table finale
    hors = con_defauts.execute(
        "SELECT COUNT(*) FROM evenements e JOIN matchs m USING (ma_no) WHERE e.minute > m.duree"
    ).fetchone()[0]
    assert hors == 0
    # C1 : le match sans feuille reste au calendrier mais n'a aucune participation
    sans = con_defauts.execute(
        """SELECT COUNT(*) FROM matchs m WHERE m.joue = 1 AND m.feuille = 0
           AND EXISTS (SELECT 1 FROM participations p WHERE p.ma_no = m.ma_no)"""
    ).fetchone()[0]
    assert sans == 0


def test_rapport_markdown(con_defauts, cfg):
    md = rapport_markdown(executer_controles(con_defauts, cfg, DATE_REFERENCE_DEMO), "R", "x")
    assert "| K3 |" in md and "Détail des défauts" in md


def test_chaque_controle_a_une_explication_simple():
    from tempsdejeu.checks import CONTROLES, EXPLICATIONS

    assert {c.code for c in CONTROLES} == set(EXPLICATIONS)
