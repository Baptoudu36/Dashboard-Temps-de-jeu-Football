"""Alertes coachs, pseudonymisation et chaîne complète (démo reproductible)."""

import hashlib
import json
import re

import pytest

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
            assert (d["statut"] == "bloqué") == (d["matchs_sup"] > cfg.regles.brule_seuil_matchs)


def test_regle_dernier_match_demo(con_propre, cfg):
    # S1 joue le samedi 19/12, S2 le dimanche 20/12 : la règle s'applique à S2, mais avec
    # les joueurs du match de S1 du 19/12, pas encore connus le lundi 14/12
    alertes = regle_dernier_match(con_propre, cfg, DATE_REFERENCE_DEMO)
    (s2,) = [a for a in alertes if a["equipe"] == "S2" and a["date"] == "2026-12-20"]
    assert s2["en_attente"] == [{"equipe": "S1", "date": "2026-12-19"}]
    assert not any(j["equipe"] == "S1" for j in s2["joueurs"])


def _base_dernier_match(tmp_path, prochain_s1):
    """J1 a joué en S2 (6/12) puis en S1 (13/12) ; S2 rejoue le 20/12, S1 le `prochain_s1`."""
    import sqlite3

    from tempsdejeu.pipeline import SCHEMA

    con = sqlite3.connect(tmp_path / "d.sqlite")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    matchs = [
        (1, "2026-12-06", "S2", 2, 1, "joué"),
        (2, "2026-12-13", "S1", 1, 1, "joué"),
        (3, "2026-12-20", "S2", 2, 0, "à venir"),
        (4, prochain_s1, "S1", 1, 0, "à venir"),
    ]
    for ma_no, d, eq, niv, joue, statut in matchs:
        con.execute(
            "INSERT INTO matchs (ma_no, date, heure, equipe, niveau, competition_type, adversaire, "
            "statut, joue, duree, feuille) VALUES (?, ?, '15:00', ?, ?, 'Championnat', 'X', ?, ?, "
            "90, ?)",
            (ma_no, d, eq, niv, statut, joue, joue),
        )
    for ma_no in (1, 2):
        con.execute(
            "INSERT INTO participations VALUES (?, 'J1', 5, 'titulaire', 1, 90, NULL, NULL, "
            "0, 0, 0, 0, '[]')",
            (ma_no,),
        )
    return con


def _s2(alertes):
    return next((a for a in alertes if a["equipe"] == "S2"), None)


def test_dernier_match_deja_joue_liste_les_joueurs(tmp_path, cfg):
    # S1 ne rejoue que le 27/12 : son dernier match avant le 20/12 est celui du 13/12
    a = _s2(regle_dernier_match(_base_dernier_match(tmp_path, "2026-12-27"), cfg, "2026-12-14"))
    assert [j["joueur"] for j in a["joueurs"]] == ["J1"] and a["en_attente"] == []


def test_dernier_match_a_venir_avant_le_match_inferieur(tmp_path, cfg):
    # S1 joue le samedi 19/12 : ce sont ses joueurs du 19/12 qui ne pourront pas descendre
    a = _s2(regle_dernier_match(_base_dernier_match(tmp_path, "2026-12-19"), cfg, "2026-12-14"))
    assert a["joueurs"] == [] and a["en_attente"] == [{"equipe": "S1", "date": "2026-12-19"}]


def test_dernier_match_sans_restriction_si_le_superieur_joue_le_meme_jour(tmp_path, cfg):
    for jour in ("2026-12-20", "2026-12-21"):
        (tmp_path / jour).mkdir()
        assert (
            _s2(regle_dernier_match(_base_dernier_match(tmp_path / jour, jour), cfg, "2026-12-14"))
            is None
        )


def test_cartons_statuts(con_propre, cfg):
    alertes = cartons(con_propre, cfg, DATE_REFERENCE_DEMO)
    assert {a["statut"] for a in alertes} <= {"suspendu", "attention"}
    for a in alertes:
        if a["statut"] == "attention":
            assert a["avertissements"] == cfg.regles.avertissements_seuil - 1
        assert a["fenetre"] <= cfg.regles.avertissements_fenetre_matchs


def _base_cartons(tmp_path, suite):
    """Base minimale : un joueur, des matchs de championnat avec ses cartons (cj, cr)."""
    import sqlite3

    from tempsdejeu.pipeline import SCHEMA

    con = sqlite3.connect(tmp_path / "c.sqlite")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    for i, (cj, cr) in enumerate(suite):
        d = f"2026-10-{i + 1:02d}"
        con.execute(
            "INSERT INTO matchs (ma_no, date, heure, equipe, niveau, competition_type, joue, "
            "duree, feuille) VALUES (?, ?, '15:00', 'S1', 1, 'Championnat', 1, 90, 1)",
            (i, d),
        )
        con.execute(
            "INSERT INTO participations VALUES (?, 'J1', 5, 'titulaire', 1, 90, NULL, NULL, "
            "0, ?, ?, 0, '[]')",
            (i, cj, cr),
        )
    return con


def test_trois_avertissements_en_dix_matchs_suspendu(tmp_path, cfg):
    con = _base_cartons(tmp_path, [(1, 0), (0, 0), (1, 0), (0, 0), (1, 0)])
    (a,) = cartons(con, cfg, "2026-10-06")
    assert a["statut"] == "suspendu" and "3 avertissements" in a["raison"]


def test_suspension_purgee_apres_un_nouveau_match(tmp_path, cfg):
    con = _base_cartons(tmp_path, [(1, 0), (1, 0), (1, 0), (0, 0)])
    assert cartons(con, cfg, "2026-10-05") == []  # compteur remis à zéro, match rejoué


def test_avertissements_hors_fenetre_ne_comptent_pas(tmp_path, cfg):
    # 3 avertissements au total, mais le premier date de plus de 10 matchs : pas de suspension
    suite = [(1, 0)] + [(0, 0)] * 8 + [(1, 0), (1, 0)]
    con = _base_cartons(tmp_path, suite)
    (a,) = cartons(con, cfg, "2026-10-12")
    assert a["statut"] == "attention" and a["avertissements"] == 2


def test_carton_rouge_suspendu(tmp_path, cfg):
    con = _base_cartons(tmp_path, [(0, 0), (0, 1)])
    (a,) = cartons(con, cfg, "2026-10-03")
    assert a["statut"] == "suspendu" and a["raison"] == "carton rouge"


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


def _donnees(chemin):
    texte = chemin.read_text(encoding="utf-8")
    return texte, json.loads(
        re.search(r'id="data" type="application/json">(.*?)</script>', texte, re.S)[1]
    )


def test_version_joueurs_sans_informations_reservees_aux_coachs():
    assert main(["demo", "--quiet"]) == 0
    _, coachs = _donnees(OUTPUT_DIR / "demo" / "index.html")
    texte, joueurs = _donnees(OUTPUT_DIR / "demo" / "joueurs.html")
    assert coachs["meta"]["vue"] == "coachs" and joueurs["meta"]["vue"] == "joueurs"
    assert coachs["qualite"] and not joueurs["qualite"]
    assert set(joueurs["alertes"]) == {"cartons"}
    assert joueurs["alertes"]["cartons"] == coachs["alertes"]["cartons"]
    assert "DÉMO" in texte
    assert "Ma saison" in texte and "Données" not in re.search(r"<nav.*?</nav>", texte, re.S)[0]


def test_logo_du_club_integre_sans_appel_reseau():
    assert main(["demo", "--quiet"]) == 0
    for nom in ("index.html", "joueurs.html"):
        texte = (OUTPUT_DIR / "demo" / nom).read_text(encoding="utf-8")
        assert 'class="logo" src="data:image/png;base64,' in texte
        assert "https://" not in re.search(r"<header.*?</header>", texte, re.S)[0]


def test_noms_de_groupes_affiches():
    assert main(["demo", "--quiet"]) == 0
    texte, donnees = _donnees(OUTPUT_DIR / "demo" / "index.html")
    assert [e["court"] for e in donnees["equipes"]] == ["R2", "R3", "D1", "D3"]
    for nom in ("Groupe R2", "Groupe R3", "Groupe D1", "Groupe D3"):
        assert nom in texte


def test_demo_n_utilise_jamais_l_identite_du_vrai_club(tmp_path):
    from tempsdejeu.config import CONFIG_DIR, load_config

    local = tmp_path / "local.toml"
    local.write_text(
        '[club]\nnom = "Vrai Club"\nnom_complet = "Vrai Club Complet"\ncl_no = "1234"\n'
        'affiliation = "987654"\nslug = "987654-vrai-club"\n'
        + "".join(f'[[equipes]]\ncode = "S{i}"\nid = "2026_1234_SEM_{i}"\n' for i in range(1, 5)),
        encoding="utf-8",
    )
    demo = load_config(CONFIG_DIR / "club.toml", local)
    reel = load_config(CONFIG_DIR / "club.toml", local, reel=True)
    assert demo.club_nom == "FC STAPS" and demo.cl_no == "0000"
    assert reel.club_nom == "Vrai Club" and reel.cl_no == "1234"
    assert [e.id for e in reel.equipes] == [f"2026_1234_SEM_{i}" for i in range(1, 5)]
    assert [e.nom for e in reel.equipes] == [e.nom for e in demo.equipes]


def test_commandes_reelles_refusent_une_identite_incomplete(tmp_path):
    from tempsdejeu.config import CONFIG_DIR, IdentiteManquante, load_config

    local = tmp_path / "local.toml"
    local.write_text('[club]\nnom = "Vrai Club"\n', encoding="utf-8")
    with pytest.raises(IdentiteManquante, match="cl_no"):
        load_config(CONFIG_DIR / "club.toml", local, reel=True)
    with pytest.raises(IdentiteManquante):
        load_config(CONFIG_DIR / "club.toml", tmp_path / "absent.toml", reel=True)


def test_badge_demo_et_fraicheur_visibles_sur_telephone():
    from tempsdejeu.config import ROOT

    css = (ROOT / "src" / "tempsdejeu" / "templates" / "_style.css").read_text(encoding="utf-8")
    petit = re.search(r"@media \(max-width:640px\)\{(.*?)\}\}", css)[1]
    assert ".right{display:none" not in petit.replace(" ", "")


def test_calendrier_fictif_aller_retour(cfg):
    from collections import Counter

    from tempsdejeu.synthetic import generer_saison

    calendrier, _ = generer_saison(cfg, defauts=False)
    for e in cfg.equipes:
        rencontres = []
        for m in sorted(calendrier, key=lambda m: m["date"]):
            if m["slug"].endswith(e.code.lower()) and m["competition"]["type"] == "Championnat":
                dom = m["recevant"]["equipeId"] == e.id
                rencontres.append(((m["visiteur"] if dom else m["recevant"])["nomAbr"], dom))
        assert len(rencontres) == 22
        assert set(Counter(r for r in rencontres).values()) == {
            1
        }  # une fois à domicile, une fois dehors
        assert set(Counter(a for a, _ in rencontres).values()) == {2}
        assert all(rencontres[i][0] != rencontres[i - 1][0] for i in range(1, 22))
