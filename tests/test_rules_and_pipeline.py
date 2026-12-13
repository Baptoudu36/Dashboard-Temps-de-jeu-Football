"""Alertes coachs, pseudonymisation et chaîne complète (démo reproductible)."""

import hashlib
import json
import re

from tempsdejeu.cli import main
from tempsdejeu.config import OUTPUT_DIR
from tempsdejeu.pipeline import nom_affiche, pseudonyme
from tempsdejeu.rules import cartons, joueurs_brules, regle_dernier_match, toutes_les_alertes
from tempsdejeu.synthetic import DATE_REFERENCE_DEMO


def test_nom_affiche_ne_garde_que_l_initiale():
    assert nom_affiche("JEAN-PIERRE", "DUPONT") == "Jean-Pierre D."
    assert nom_affiche("léo", "m") == "Léo M."
    assert nom_affiche("ANNE MARIE", "") == "Anne Marie"


def test_pseudonyme_stable_et_sale():
    assert pseudonyme("abc", "sel1") == pseudonyme("abc", "sel1")
    assert pseudonyme("abc", "sel1") != pseudonyme("abc", "sel2")
    assert re.fullmatch(r"J[0-9a-f]{10}", pseudonyme("abc", "sel1"))


def test_brules_respectent_le_seuil(con_propre, cfg):
    for a in joueurs_brules(con_propre, cfg, DATE_REFERENCE_DEMO):
        for d in a["details"]:
            assert d["matchs_sup"] >= cfg.regles.brule_alerte_a_partir_de
            assert (d["statut"] == "brûlé") == (d["matchs_sup"] > cfg.regles.brule_seuil_matchs)


def test_regle_dernier_match_demo(con_propre, cfg):
    # S1 joue le samedi 19/12, S2 le dimanche 20/12 : la règle s'applique à S2
    alertes = regle_dernier_match(con_propre, cfg, DATE_REFERENCE_DEMO)
    assert any(a["equipe"] == "S2" and a["date"] == "2026-12-20" for a in alertes)


def test_cartons_statuts(con_propre, cfg):
    for a in cartons(con_propre, cfg, DATE_REFERENCE_DEMO):
        if a["statut"] == "suspension probable":
            assert a["avertissements"] >= cfg.regles.avertissements_seuil
        assert a["fenetre"] <= cfg.regles.avertissements_fenetre_matchs


def test_toutes_les_alertes_cles(con_propre, cfg):
    assert set(toutes_les_alertes(con_propre, cfg, DATE_REFERENCE_DEMO)) == {
        "brules",
        "dernier_match",
        "cartons",
        "enchainement",
        "sous_utilises",
    }


def test_demo_de_bout_en_bout_et_reproductible(capsys):
    empreintes = []
    for _ in range(2):
        assert main(["demo", "--quiet"]) == 0
        html = (OUTPUT_DIR / "demo" / "index.html").read_bytes()
        empreintes.append(hashlib.sha256(html).hexdigest())
    assert empreintes[0] == empreintes[1], "deux exécutions doivent donner le même fichier"
    texte = html.decode()
    donnees = json.loads(
        re.search(r'id="data" type="application/json">(.*?)</script>', texte, re.S)[1]
    )
    assert donnees["meta"]["mode"] == "demo"
    assert all(m["url"] == "" for m in donnees["matchs"])
    assert "DÉMO" in texte
    assert (OUTPUT_DIR / "demo" / "rapport-qualite.md").exists()
    assert (
        (OUTPUT_DIR / "demo" / "joueurs.csv").read_text(encoding="utf-8-sig").startswith("joueur;")
    )


def test_mode_strict_echoue_sur_defauts():
    assert main(["demo", "--quiet", "--strict"]) == 1
    assert main(["demo", "--quiet", "--strict", "--sans-defauts"]) == 0
