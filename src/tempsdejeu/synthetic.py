"""Génération d'une saison FICTIVE, au format exact des données brutes collectées.

Sert à trois choses : la démonstration publique (aucune donnée personnelle), la relance du
projet par un tiers sans navigateur ni accès FFF, et les tests (défauts injectés connus).

Tout est déterministe (graine 42) : deux exécutions produisent exactement les mêmes fichiers.
Les noms sont inventés (prénom + initiale), le club (« FC STAPS ») et ses adversaires aussi :
noms de lieux imaginaires, une poule de 12 par groupe, calendrier aller-retour de 22 journées.
"""

from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .config import Config

GRAINE = 42
DATE_REFERENCE_DEMO = "2026-12-14"  # un lundi : les matchs du week-end sont saisis
DATE_COLLECTE_DEMO = "2026-12-14T07:30:00+00:00"

PRENOMS = [
    "Achille",
    "Alexis",
    "Amine",
    "Aloïs",
    "Ambroise",
    "Axel",
    "Anatole",
    "Aristide",
    "Armand",
    "Clément",
    "Corentin",
    "Damien",
    "Dylan",
    "Enzo",
    "Ethan",
    "Auguste",
    "Gabin",
    "Barnabé",
    "Ilyes",
    "Jules",
    "Kevin",
    "Killian",
    "Léo",
    "Loïc",
    "Lucas",
    "Maël",
    "Malik",
    "Basile",
    "Maxime",
    "Mehdi",
    "Célestin",
    "Côme",
    "Nolan",
    "Paul",
    "Pierre",
    "Émilien",
    "Rayan",
    "Faustin",
    "Sacha",
    "Samuel",
    "Théo",
    "Thomas",
    "Félicien",
    "Gaspard",
    "Gustave",
    "Yanis",
    "Yohan",
    "Casimir",
    "Zakaria",
    "Honoré",
    "Ignace",
    "Rémi",
    "Isidore",
    "Lilian",
    "Kylian",
    "Evan",
    "Joachim",
    "Jérémy",
    "Mathéo",
    "Louka",
    "Aurélien",
    "Cédric",
    "Fabien",
    "Grégory",
    "Hamza",
    "Ismaël",
    "Jason",
    "Karim",
    "Ludovic",
    "Marius",
    "Lazare",
    "Océan",
    "Patrice",
    "Raphaël",
    "Steven",
    "Timothée",
    "Ugo",
    "Wassim",
    "Yassine",
]
INITIALES = "ABCDEFGHJKLMNPRSTV"
# Clubs adverses imaginaires (noms de lieux inventés). Une poule de 12 équipes par groupe :
# le club et 11 adversaires, rencontrés une fois à l'aller et une fois au retour.
POULES = {
    "S1": (
        "AS Brumeval",
        "US Lunecombe",
        "ES Ormevent",
        "FC Sablerive",
        "SC Clairgrès",
        "AJ Roncefleur",
        "CS Ventbrise",
        "US Mirelande",
        "AS Givrelune",
        "FC Hautebrume",
        "Olympique Brisemer",
    ),
    "S2": (
        "ES Pierrelune",
        "SL Fougelune",
        "FC Valsombre",
        "AS Cendremont",
        "US Ambrelac",
        "Stade Corbelune",
        "AS Brumeval 2",
        "US Thymerive",
        "FC Opalmont",
        "ES Saulebrume",
        "US Lunecombe 2",
    ),
    "S3": (
        "Entente Lichenval",
        "AS Nacrelieu",
        "FC Argilac",
        "US Sorbelande",
        "SC Cobaltrive",
        "ES Ardoisemont",
        "FC Sablerive 2",
        "AS Tourbelune",
        "US Jaspeval",
        "CS Ombrelac",
        "SL Fougelune 2",
    ),
    "S4": (
        "AS Ondeval",
        "FC Silexmont",
        "US Mistralac",
        "ES Bruinemont",
        "AJ Roncefleur 3",
        "SC Clairgrès 3",
        "AS Givrelune 3",
        "Stade Corbelune 2",
        "FC Argilac 2",
        "US Ambrelac 3",
        "ES Ormevent 3",
    ),
}
COUPES = {
    "CF": ("Stade Cristalmer", "FC Quartzeville", "US Verveine", "AS Merlune", "ES Brumecourt"),
    "CR": ("US Mirelande 2", "CS Ventbrise 2", "FC Hautebrume 2"),
    "AM": ("Entente Grisaille", "FC Opalmont 2"),
}


@dataclass
class Joueur:
    in_no: str
    prenom: str
    nom: str
    niveau: int  # équipe de rattachement (1 = S1)
    qualite: float
    gardien: bool = False
    chaud: bool = False  # prend plus de cartons
    navette: bool = False  # joueur de S2 régulièrement appelé en S1
    cartons: list = field(default_factory=list)


def _iso(jour: date, heure: str) -> str:
    # heure d'été jusqu'au dernier dimanche d'octobre (25/10/2026), puis heure d'hiver
    decalage = "+02:00" if jour < date(2026, 10, 25) or jour >= date(2027, 3, 28) else "+01:00"
    return f"{jour.isoformat()}T{heure}:00{decalage}"


def _effectif(rng: random.Random) -> list[Joueur]:
    joueurs = []
    prenoms = PRENOMS[:]
    rng.shuffle(prenoms)
    k = 0
    for niveau, n in ((1, 19), (2, 19), (3, 19), (4, 20)):
        for i in range(n):
            joueurs.append(
                Joueur(
                    in_no=f"SYN{1000 + k}",
                    prenom=prenoms[k % len(prenoms)].upper(),
                    nom=rng.choice(INITIALES),
                    niveau=niveau,
                    qualite=rng.random(),
                    gardien=i < 2,
                    chaud=rng.random() < 0.12,
                    navette=niveau == 2 and 2 <= i < 5,
                )
            )
            k += 1
    return joueurs


def _competitions(cfg: Config) -> dict[str, dict]:
    eq = {e.code: e for e in cfg.equipes}
    return {
        "S1": {"cpNo": "900101", "nom": f"{eq['S1'].championnat} (fictif)", "type": "Championnat"},
        "S2": {"cpNo": "900102", "nom": f"{eq['S2'].championnat} (fictif)", "type": "Championnat"},
        "S3": {"cpNo": "900103", "nom": f"{eq['S3'].championnat} (fictif)", "type": "Championnat"},
        "S4": {"cpNo": "900104", "nom": f"{eq['S4'].championnat} (fictif)", "type": "Championnat"},
        "CF": {"cpNo": "900201", "nom": "Coupe de France (fictif)", "type": "Coupe"},
        "CR": {"cpNo": "900202", "nom": "Coupe des réserves (fictif)", "type": "Coupe"},
        "AM": {"cpNo": "900301", "nom": "Matchs amicaux (fictif)", "type": "Autre"},
    }


def _programme() -> list[tuple[str, str, date, str]]:
    """(équipe, compétition, date, heure) de toute la saison."""
    prog: list[tuple[str, str, date, str]] = []
    samedi = date(2026, 9, 5)
    for semaine in range(15):  # du 5/6 septembre au 12/13 décembre
        sam, dim = samedi + timedelta(weeks=semaine), samedi + timedelta(weeks=semaine, days=1)
        coupe_s1 = semaine in (1, 4, 7)
        prog.append(("S1", "CF" if coupe_s1 else "S1", sam, "18:30"))
        if semaine not in (3, 9):
            prog.append(("S2", "S2", dim, "15:00"))
        if semaine not in (5,):
            prog.append(("S3", "CR" if semaine == 8 else "S3", dim, "15:00"))
        if semaine not in (2, 10):
            prog.append(("S4", "S4", dim, "13:00"))
    prog.append(("S1", "AM", date(2026, 8, 22), "18:00"))
    prog.append(("S2", "AM", date(2026, 8, 23), "16:00"))
    prog.append(("S1", "CF", date(2026, 8, 8), "17:00"))  # deviendra « à venir » (défaut C4)
    # matchs à venir : 19/20 décembre, puis un week-end sur deux de janvier à mai, jusqu'à
    # compléter les 22 journées de championnat de chaque groupe (poule de 12, aller-retour)
    futurs = [date(2026, 12, 19)] + [date(2027, 1, 9) + timedelta(weeks=2 * w) for w in range(10)]
    deja = {c: sum(1 for p in prog if p[0] == c and p[1] == c) for c in POULES}
    for code, heure, decalage in (
        ("S1", "18:30", 0),
        ("S2", "15:00", 1),
        ("S3", "15:00", 1),
        ("S4", "13:00", 1),
    ):
        for sam in futurs[: JOURNEES - deja[code]]:
            prog.append((code, code, sam + timedelta(days=decalage), heure))
    return sorted(prog, key=lambda p: (p[2], p[3]))


JOURNEES = 2 * len(POULES["S1"])  # 22 journées : chaque adversaire à l'aller et au retour


def _adversaires(rng: random.Random, prog: list[tuple[str, str, date, str]]) -> list[tuple]:
    """(adversaire, à domicile) de chaque match : calendrier aller-retour par groupe.

    Aller : les 11 adversaires dans un ordre tiré au sort, domicile et extérieur en alternance.
    Retour : le même ordre, lieux inversés. Coupes et amicaux : adversaires tirés au sort.
    """
    ordre = {code: rng.sample(noms, len(noms)) for code, noms in POULES.items()}
    journee = dict.fromkeys(POULES, 0)
    sorties = []
    for code, comp, _, _ in prog:
        if comp == code:
            n = journee[code]
            journee[code] += 1
            aller = n < len(ordre[code])
            k = n % len(ordre[code])
            sorties.append((ordre[code][k], (k % 2 == 0) == aller))
        else:
            sorties.append((rng.choice(COUPES[comp]), rng.random() < 0.5))
    return sorties


def _choisir(
    rng: random.Random, joueurs: list[Joueur], niveau: int, pris: set[str], nb_banc: int
) -> tuple[list[Joueur], list[Joueur]]:
    def score(j: Joueur) -> float:
        bonus = {0: 2.2, 1: 0.6, -1: 0.9}.get(j.niveau - niveau, -9)
        if j.navette and niveau == 1:
            bonus = 2.0
        return j.qualite + bonus + rng.gauss(0, 0.35)

    dispo = [j for j in joueurs if j.in_no not in pris and rng.random() > 0.12]
    gardiens = sorted([j for j in dispo if j.gardien], key=score, reverse=True)
    champ = sorted([j for j in dispo if not j.gardien], key=score, reverse=True)
    titulaires = gardiens[:1] + champ[: 11 - len(gardiens[:1])]
    banc = champ[len(titulaires) - len(gardiens[:1]) :][:nb_banc]
    return titulaires, banc


def _match(
    rng: random.Random,
    cfg: Config,
    joueurs: list[Joueur],
    code: str,
    comp: dict,
    jour: date,
    heure: str,
    ma_no: int,
    pris: set[str],
    joue: bool,
    adv: str,
    domicile: bool,
) -> dict:
    eq = cfg.equipe_par_code(code)
    club = {
        "clNo": cfg.cl_no,
        "nomAbr": f"{cfg.club_nom.upper()} {eq.niveau}".replace(" 1", ""),
        "equipeId": eq.id,
        "buts": None,
        "tirBut": 0,
        "forfaitGene": False,
    }
    autre = {
        "clNo": "999999",
        "nomAbr": adv.upper(),
        "equipeId": "2026_999999_SEM_1",
        "buts": None,
        "tirBut": 0,
        "forfaitGene": False,
    }
    cote = "recevant" if domicile else "visiteur"
    base = {
        "maNo": ma_no,
        "date": _iso(jour, heure),
        "slug": f"{ma_no}-demo-{code.lower()}",
        "statut": "joué" if joue else "à venir",
        "joue": joue,
        "prolongation": False,
        "tirsAuBut": False,
        "competition": {**comp, "niveau": "Ligue" if eq.niveau <= 2 else "District"},
        "journee": None,
        "recevant": club if domicile else autre,
        "visiteur": autre if domicile else club,
    }
    if not joue:
        return base

    nb_banc = 3 if eq.niveau <= 2 else rng.choice([3, 4, 5])
    titulaires, banc = _choisir(rng, joueurs, eq.niveau, pris, nb_banc)
    pris.update(j.in_no for j in titulaires + banc)
    compo = [{"j": j, "maillot": i + 1, "type": "titulaire"} for i, j in enumerate(titulaires)]
    compo += [{"j": j, "maillot": 12 + i, "type": "remplacant"} for i, j in enumerate(banc)]

    # remplacements
    sur_terrain = {j.in_no: 0 for j in titulaires}
    sortis: dict[str, int] = {}
    evts: list[dict] = []
    minutes_rempl = sorted(
        rng.sample(range(46, 89), k=rng.randint(max(0, len(banc) - 2), len(banc)))
    )
    for i, m in enumerate(minutes_rempl):
        candidats = [
            x for x in sur_terrain if not next(j for j in titulaires + banc if j.in_no == x).gardien
        ]
        sortant = rng.choice(candidats)
        entrant = banc[i]
        del sur_terrain[sortant]
        sortis[sortant] = m
        sur_terrain[entrant.in_no] = m
        evts.append(
            {"minute": m, "type": "remplacement", "sortant": sortant, "entrant": entrant.in_no}
        )
    # rotation (District) : un joueur sorti revient
    if eq.niveau >= 3 and sortis and rng.random() < 0.5:
        revenant, m_sortie = rng.choice(list(sortis.items()))
        m = min(89, m_sortie + rng.randint(5, 20))
        candidats = [
            x
            for x, debut in sur_terrain.items()
            if debut < m and not next(j for j in titulaires + banc if j.in_no == x).gardien
        ]
        if candidats and m > max((e["minute"] for e in evts), default=0):
            sortant = rng.choice(candidats)
            del sur_terrain[sortant]
            sur_terrain[revenant] = m
            evts.append(
                {"minute": m, "type": "remplacement", "sortant": sortant, "entrant": revenant}
            )

    fin_rempl = max((e["minute"] for e in evts), default=0)

    # joueurs présents de façon continue de la minute m jusqu'à la fin, sans remplacement ensuite
    def stables(m: int) -> list[str]:
        impliques = {e[k] for e in evts if e["minute"] >= m for k in ("sortant", "entrant")}
        return [x for x, debut in sur_terrain.items() if debut <= m and x not in impliques]

    def en_jeu_a(m: int) -> list[str]:
        presents = {j.in_no for j in titulaires}
        for e in sorted(evts, key=lambda e: e["minute"]):
            if e["minute"] <= m and e["type"] == "remplacement":
                presents.discard(e["sortant"])
                presents.add(e["entrant"])
        return sorted(presents)

    par_id = {j.in_no: j for j in titulaires + banc}
    cartons = []
    for _ in range(rng.choice([0, 0, 1, 1, 1, 2])):
        m = rng.randint(10, 90)
        cands = en_jeu_a(m)
        poids = [3 if par_id[x].chaud else 1 for x in cands]
        cartons.append(
            {"minute": m, "type": "carton-jaune", "sortant": rng.choices(cands, poids)[0]}
        )
    exclu: str | None = None
    if rng.random() < 0.05:
        m = rng.randint(max(30, fin_rempl + 1), 89) if fin_rempl < 88 else None
        if m:
            cands = stables(m)
            if cands:
                exclu = rng.choice(cands)
                cartons.append({"minute": m, "type": "carton-rouge", "sortant": exclu})
    if eq.niveau >= 3 and rng.random() < 0.15:
        m = rng.randint(max(20, fin_rempl + 1), 80) if fin_rempl < 79 else None
        if m:
            cands = [x for x in stables(m) if x != exclu]
            if cands:
                cartons.append({"minute": m, "type": "carton-blanc", "sortant": rng.choice(cands)})

    buts_pour = min(6, int(rng.expovariate(0.75)))
    buts_contre = min(6, int(rng.expovariate(0.8)))
    buts = []
    for _ in range(buts_pour):
        m = rng.randint(1, 90)
        cands = [
            x
            for x in en_jeu_a(m)
            if not par_id[x].gardien
            and not any(
                c["sortant"] == x and c["type"] != "carton-jaune" and c["minute"] <= m
                for c in cartons
            )
        ]
        if cands:
            buts.append({"minute": m, "type": "but", "sortant": rng.choice(cands)})
    buts_pour = len(buts)
    club["buts"], autre["buts"] = buts_pour, buts_contre

    def personne(in_no: str | None) -> dict | None:
        if in_no is None:
            return None
        j = par_id[in_no]
        return {"inNo": j.in_no, "prenom": j.prenom, "nom": j.nom}

    moments = []
    for e in sorted(evts + cartons + buts, key=lambda e: e["minute"]):
        moments.append(
            {
                "minute": e["minute"],
                "minuteProlongation": 0 if e["type"].startswith("carton") else None,
                "type": e["type"],
                "clubType": cote,
                "joueur": personne(e["sortant"]),
                "remplacant": personne(e.get("entrant")),
            }
        )
    for _ in range(buts_contre):
        moments.append(
            {
                "minute": rng.randint(1, 90),
                "minuteProlongation": None,
                "type": "but",
                "clubType": "visiteur" if domicile else "recevant",
                "joueur": None,
                "remplacant": None,
            }
        )
    moments.sort(key=lambda e: e["minute"])

    club["composition"] = [
        {
            "inNo": c["j"].in_no,
            "prenom": c["j"].prenom,
            "nom": c["j"].nom,
            "maillot": c["maillot"],
            "type": c["type"],
        }
        for c in compo
    ]
    return {
        **base,
        "fmiNo": 80000000 + ma_no % 1000000,
        "matchArrete": False,
        "matchNonJoue": False,
        "momentsForts": moments,
        "coteClub": cote,
        "source": {"url": f"(démo) match fictif {ma_no}", "collecte_le": DATE_COLLECTE_DEMO},
    }


def generer_saison(cfg: Config, defauts: bool = True) -> tuple[list[dict], dict[int, dict]]:
    rng = random.Random(GRAINE)
    joueurs = _effectif(rng)
    comps = _competitions(cfg)
    ref = date.fromisoformat(DATE_REFERENCE_DEMO)
    calendrier: list[dict] = []
    details: dict[int, dict] = {}
    pris_par_jour: dict[date, set[str]] = {}
    programme = _programme()
    for i, ((code, comp_code, jour, heure), (adv, domicile)) in enumerate(
        zip(programme, _adversaires(rng, programme), strict=True)
    ):
        joue = jour < ref
        ma_no = 70_000_000 + i
        # un joueur ne joue pas deux fois le même week-end
        we = jour - timedelta(days=(jour.weekday() - 5) % 7) if jour.weekday() >= 5 else jour
        pris = pris_par_jour.setdefault(we, set())
        m = _match(
            rng, cfg, joueurs, code, comps[comp_code], jour, heure, ma_no, pris, joue, adv, domicile
        )
        entree = {
            k: copy.deepcopy(v)
            for k, v in m.items()
            if k
            not in ("fmiNo", "matchArrete", "matchNonJoue", "momentsForts", "coteClub", "source")
        }
        for cote in ("recevant", "visiteur"):
            entree[cote].pop("composition", None)
        calendrier.append(entree)
        if joue:
            details[ma_no] = m
    if defauts:
        injecter_defauts(calendrier, details)
    return calendrier, details


def injecter_defauts(calendrier: list[dict], details: dict[int, dict]) -> None:
    """Un défaut connu par contrôle : les tests vérifient que chacun est détecté."""
    joues = sorted(details)

    def match_de(code: str, n: int = 0) -> int:
        trouves = [
            ma
            for ma in joues
            if ma in details
            and details[ma]["slug"].endswith(code.lower())
            and details[ma]["competition"]["type"] != "Autre"
        ]
        return trouves[n]

    def compo(ma: int) -> list[dict]:
        return details[ma][details[ma]["coteClub"]]["composition"]

    # U1 : un match présent deux fois dans le calendrier
    double = next(e for e in calendrier if e["maNo"] == match_de("s3", 2))
    calendrier.append(copy.deepcopy(double))
    # U2 : un joueur inscrit deux fois sur la même feuille
    c = compo(match_de("s4", 1))
    c.append(copy.deepcopy(c[-1]))
    # U3 : deux joueurs avec le même numéro
    compo(match_de("s2", 2))[-1]["maillot"] = 9
    # E1 : minute d'avertissement hors du match
    d = details[match_de("s2", 3)]
    d["momentsForts"].append(
        {
            "minute": 134,
            "minuteProlongation": 0,
            "type": "carton-jaune",
            "clubType": d["coteClub"],
            "joueur": compo(d["maNo"])[3] | {},
            "remplacant": None,
        }
    )
    for k in ("maillot", "type"):
        d["momentsForts"][-1]["joueur"].pop(k, None)
    # E2 : numéro de maillot impossible
    compo(match_de("s3", 3))[-1]["maillot"] = 0
    # E3 : score adverse manquant
    ma = match_de("s1", 4)
    entree = next(e for e in calendrier if e["maNo"] == ma)
    autre = "visiteur" if details[ma]["coteClub"] == "recevant" else "recevant"
    entree[autre]["buts"] = None
    # C1 : match joué sans feuille de match
    del details[match_de("s4", 4)]
    # C2 : 10 titulaires seulement
    ma = match_de("s3", 5)
    impliques = {
        (e[k] or {}).get("inNo")
        for e in details[ma]["momentsForts"]
        for k in ("joueur", "remplacant")
    }
    titu = [x for x in compo(ma) if x["type"] == "titulaire" and x["inNo"] not in impliques]
    compo(ma).remove(titu[-1])
    # C3 : un but du club sans buteur
    for ma in joues[::-1]:
        d = details.get(ma)
        if d and any(
            e["type"] == "but" and e["clubType"] == d["coteClub"] for e in d["momentsForts"]
        ):
            i = next(
                i
                for i, e in enumerate(d["momentsForts"])
                if e["type"] == "but" and e["clubType"] == d["coteClub"]
            )
            del d["momentsForts"][i]
            break
    # C4 : le match de coupe du 8 août jamais saisi (reste « à venir »)
    for e in calendrier:
        if e["date"].startswith("2026-08-08"):
            e["statut"], e["joue"] = "à venir", False
            details.pop(e["maNo"], None)
    # K1 : remplacement d'un joueur qui n'était pas sur le terrain
    for ma in joues:
        d = details.get(ma)
        if not d or "-s2" not in d["slug"]:
            continue
        rempl = [e for e in d["momentsForts"] if e["type"] == "remplacement"]
        banc = [x for x in compo(ma) if x["type"] == "remplacant"]
        entrants = {e["remplacant"]["inNo"] for e in rempl}
        non_entres = [x for x in banc if x["inNo"] not in entrants]
        if rempl and non_entres:
            x = non_entres[0]
            rempl[0]["joueur"] = {"inNo": x["inNo"], "prenom": x["prenom"], "nom": x["nom"]}
            break
    # K3 : un joueur de S2 aligné aussi en S3 le même jour
    for ma2 in joues:
        d2 = details.get(ma2)
        if not d2 or "-s2" not in d2["slug"]:
            continue
        jour = d2["date"][:10]
        ma3 = next(
            (
                m
                for m in joues
                if details.get(m)
                and "-s3" in details[m]["slug"]
                and details[m]["date"][:10] == jour
                and m != match_de("s3", 5)
            ),
            None,
        )
        if ma3:
            j2 = next(x for x in compo(ma2) if x["type"] == "titulaire" and x["maillot"] == 7)
            evts3 = details[ma3]["momentsForts"]
            for x in compo(ma3):
                if (
                    x["type"] == "titulaire"
                    and x["maillot"] == 10
                    and not any(
                        (e["joueur"] or {}).get("inNo") == x["inNo"]
                        or (e["remplacant"] or {}).get("inNo") == x["inNo"]
                        for e in evts3
                    )
                ):
                    x.update({k: j2[k] for k in ("inNo", "prenom", "nom")})
                    break
            else:
                continue
            break
    # K4 : match joué daté dans le futur (erreur d'année)
    ma = match_de("s4", 6)
    for e in [*calendrier, details[ma]]:
        if e["maNo"] == ma:
            e["date"] = "2027" + e["date"][4:]


def ecrire_saison(raw_dir: Path, calendrier: list[dict], details: dict[int, dict]) -> None:
    (raw_dir / "matchs").mkdir(parents=True, exist_ok=True)
    for f in (raw_dir / "matchs").glob("*.json"):
        f.unlink()
    (raw_dir / "calendrier.json").write_text(
        json.dumps(calendrier, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    for ma, d in details.items():
        (raw_dir / "matchs" / f"{ma}.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    (raw_dir / "collecte.json").write_text(
        json.dumps(
            {
                "derniere_collecte": DATE_COLLECTE_DEMO,
                "matchs_listes": len(calendrier),
                "feuilles_lues": len(details),
                "erreurs": [],
                "duree_secondes": 0,
                "mode": "démo (données fictives)",
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
