"""Règles de calcul du temps de jeu (cœur métier)."""

from tempsdejeu.minutes import Evenement, calculer_temps_de_jeu

TITU = [f"T{i}" for i in range(1, 12)]
BANC = ["R1", "R2", "R3"]


def rempl(m, sortant, entrant):
    return Evenement(m, "remplacement", sortant, entrant)


def test_titulaire_sans_evenement_joue_90():
    r = calculer_temps_de_jeu(TITU, BANC, [])
    assert all(r.minutes[t] == 90 for t in TITU)
    assert all(r.minutes[b] == 0 for b in BANC)
    assert sum(r.minutes.values()) == 11 * 90
    assert r.participe == set(TITU)
    assert not r.anomalies


def test_remplacement_simple():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(60, "T9", "R1")])
    assert r.minutes["T9"] == 60 and r.sortie["T9"] == 60
    assert r.minutes["R1"] == 30 and r.entree["R1"] == 60
    assert sum(r.minutes.values()) == 990


def test_remplacant_entre_a_la_derniere_minute_a_participe():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(90, "T9", "R1")])
    assert r.minutes["R1"] == 0
    assert "R1" in r.participe


def test_rotation_district_joueur_qui_revient():
    evts = [rempl(55, "T7", "R1"), rempl(70, "T8", "T7")]
    r = calculer_temps_de_jeu(TITU, BANC, evts)
    assert r.minutes["T7"] == 55 + 20
    assert r.intervalles["T7"] == [(0, 55), (70, 90)]
    assert sum(r.minutes.values()) == 990


def test_carton_rouge_reduit_le_temps_de_jeu_de_l_equipe():
    r = calculer_temps_de_jeu(TITU, BANC, [Evenement(30, "carton-rouge", "T4")])
    assert r.minutes["T4"] == 30
    assert sum(r.minutes.values()) == 990 - 60


def test_carton_blanc_exclut_dix_minutes():
    r = calculer_temps_de_jeu(TITU, BANC, [Evenement(40, "carton-blanc", "T5")])
    assert r.minutes["T5"] == 80
    assert r.intervalles["T5"] == [(0, 40), (50, 90)]


def test_carton_blanc_en_fin_de_match():
    r = calculer_temps_de_jeu(TITU, BANC, [Evenement(85, "carton-blanc", "T5")])
    assert r.minutes["T5"] == 85


def test_expulse_ne_peut_pas_revenir():
    evts = [rempl(20, "T3", "R1"), Evenement(30, "carton-rouge", "T3"), rempl(50, "T2", "T3")]
    r = calculer_temps_de_jeu(TITU, BANC, evts)
    assert r.minutes["T3"] == 20
    assert [a.code for a in r.anomalies] == ["entrant_expulse"]


def test_prolongation_120_minutes():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(100, "T9", "R1")], duree=120)
    assert r.minutes["T1"] == 120 and r.minutes["T9"] == 100 and r.minutes["R1"] == 20


def test_minute_hors_match_est_bornee_et_signalee():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(97, "T9", "R1")])
    assert r.minutes["T9"] == 90 and r.minutes["R1"] == 0
    assert r.anomalies[0].code == "minute_hors_match"


def test_sortant_absent_du_terrain_est_une_anomalie():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(60, "R2", "R1")])
    assert [a.code for a in r.anomalies] == ["sortant_absent"]
    assert sum(r.minutes.values()) == 990 + 30  # 12 joueurs sur le terrain : détecté par K2


def test_entrant_deja_en_jeu_est_une_anomalie():
    r = calculer_temps_de_jeu(TITU, BANC, [rempl(60, "T9", "T8")])
    assert [a.code for a in r.anomalies] == ["entrant_deja_en_jeu"]


def test_ordre_des_evenements_indifferent():
    evts = [rempl(70, "T8", "R2"), rempl(55, "T7", "R1")]
    assert (
        calculer_temps_de_jeu(TITU, BANC, evts).minutes
        == calculer_temps_de_jeu(TITU, BANC, list(reversed(evts))).minutes
    )
