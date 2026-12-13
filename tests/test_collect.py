"""Minimisation des données collectées (RGPD) et format brut attendu."""

from tempsdejeu.collect import _a_rafraichir, _ng_state, minimiser_detail, minimiser_liste

CLUB = "0000"


def detail_fff():
    """Extrait au format de la page match FFF (valeurs inventées)."""

    def compo(prefixe):
        return [
            {
                "prenom": "PRENOM",
                "nom": "X",
                "inNo": f"{prefixe}{i}",
                "maillot": i,
                "type": "titulaire" if i <= 11 else "remplacant",
                "momentsForts": [],
            }
            for i in range(1, 15)
        ]

    return {
        "maNo": 123,
        "date": "2026-12-12T18:30:00+01:00",
        "slug": "123-a-b",
        "maStatutLib": "joué",
        "joue": True,
        "prolongation": False,
        "tirsAuBut": False,
        "fmiNo": 9,
        "matchArrete": False,
        "competition": {
            "donneesFormatees": {"cpNo": "1", "nom": "Régional 2", "type": "Championnat"}
        },
        "recevant": {
            "club": {"clNo": CLUB, "nomAbr": "FC STAPS"},
            "equipe": {"id": "2026_0000_SEM_1"},
            "buts": 2,
            "composition": compo("A"),
        },
        "visiteur": {
            "club": {"clNo": "42", "nomAbr": "ADVERSAIRE"},
            "equipe": {"id": "2026_42_SEM_1"},
            "buts": 1,
            "composition": compo("B"),
        },
        "momentsForts": [
            {
                "joueur": {"prenom": "P", "nom": "N", "inNo": "A9"},
                "minute": 10,
                "type": "but",
                "clubType": "recevant",
            },
            {
                "joueur": {"prenom": "ADV", "nom": "Z", "inNo": "B9"},
                "minute": 20,
                "type": "but",
                "clubType": "visiteur",
            },
            {
                "joueur": {"prenom": "P", "nom": "N", "inNo": "A7"},
                "remplacant": {"prenom": "Q", "nom": "M", "inNo": "A12"},
                "minute": 60,
                "type": "remplacement",
                "clubType": "recevant",
            },
        ],
        "officiels": [{"in_nom": "ARBITRE", "in_prenom": "NOM", "role": "Arbitre centre"}],
        "stade": {"nom": "Stade", "adresse": ["rue"]},
    }


def test_minimisation_supprime_adversaires_arbitres_et_stade():
    d = minimiser_detail(detail_fff(), CLUB)
    assert d["coteClub"] == "recevant"
    assert len(d["recevant"]["composition"]) == 14
    assert "composition" not in d["visiteur"]
    assert "officiels" not in d and "stade" not in d
    adverses = [e for e in d["momentsForts"] if e["clubType"] == "visiteur"]
    assert adverses and all(e["joueur"] is None for e in adverses)
    assert "ARBITRE" not in str(d) and "ADV" not in str(d).replace("ADVERSAIRE", "")


def test_minimisation_garde_les_remplacements_du_club():
    d = minimiser_detail(detail_fff(), CLUB)
    rempl = next(e for e in d["momentsForts"] if e["type"] == "remplacement")
    assert rempl["joueur"]["inNo"] == "A7" and rempl["remplacant"]["inNo"] == "A12"


def test_minimiser_liste():
    e = minimiser_liste({"donneesFormatees": detail_fff()})
    assert e["maNo"] == 123 and e["recevant"]["equipeId"] == "2026_0000_SEM_1"
    assert "composition" not in e["recevant"]


def test_ng_state():
    html = '<script id="ng-state" type="application/json">{"a": 1}</script>'
    assert _ng_state(html) == {"a": 1}
    assert _ng_state("<html></html>") == {}


def test_rafraichissement_incremental(tmp_path):
    from datetime import date

    e = {"maNo": 1, "joue": True, "date": "2026-11-01T15:00:00+01:00"}
    assert _a_rafraichir(e, tmp_path, False, date(2026, 12, 14))  # jamais lue
    (tmp_path / "1.json").write_text("{}")
    assert not _a_rafraichir(e, tmp_path, False, date(2026, 12, 14))  # ancienne, déjà lue
    assert _a_rafraichir(e, tmp_path, True, date(2026, 12, 14))  # --refresh
    assert _a_rafraichir(e, tmp_path, False, date(2026, 11, 5))  # récente : relue
    assert not _a_rafraichir({**e, "joue": False}, tmp_path, True, date(2026, 12, 14))
