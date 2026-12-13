"""Calcul du temps de jeu d'un match à partir de la composition et des événements.

Fonction pure, sans accès aux fichiers : c'est le cœur métier, entièrement couvert par les tests.

Règles :
- un titulaire est sur le terrain à la minute 0 ;
- un remplacement à la minute m fait sortir le joueur `sortant` et entrer le joueur `entrant` ;
  un joueur remplacé peut revenir plus tard (remplacements « à la volée » en District) ;
- un carton rouge fait sortir définitivement le joueur à la minute m ;
- un carton blanc l'exclut temporairement de m à m + 10 minutes (configurable) ;
- à la fin du match (90 min, ou 120 avec prolongation), tous les joueurs encore en jeu sortent ;
- les arrêts de jeu ne sont pas connus : une minute supérieure à la durée est ramenée à la durée.
Chaque incohérence est renvoyée comme anomalie (elle alimente les contrôles qualité).
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Evenement:
    minute: int
    type: str  # "remplacement", "carton-rouge", "carton-blanc" (les autres types sont ignorés)
    sortant: str | None = None  # joueur concerné (sortant pour un remplacement)
    entrant: str | None = None  # joueur entrant (remplacement uniquement)


@dataclass(frozen=True)
class Anomalie:
    code: str
    minute: int
    joueur: str | None
    message: str


@dataclass
class TempsDeJeu:
    minutes: dict[str, int] = field(default_factory=dict)
    entree: dict[str, int | None] = field(default_factory=dict)
    sortie: dict[str, int | None] = field(default_factory=dict)
    intervalles: dict[str, list[tuple[int, int]]] = field(default_factory=dict)
    participe: set[str] = field(default_factory=set)  # est entré sur le terrain (même 0 min)
    anomalies: list[Anomalie] = field(default_factory=list)


_ORDRE = {"carton-rouge": 0, "carton-blanc": 1, "remplacement": 2, "retour": 3}


def calculer_temps_de_jeu(
    titulaires: list[str],
    remplacants: list[str],
    evenements: list[Evenement],
    duree: int = 90,
    carton_blanc_minutes: int = 10,
) -> TempsDeJeu:
    res = TempsDeJeu()
    effectif = list(dict.fromkeys([*titulaires, *remplacants]))
    for j in effectif:
        res.intervalles[j] = []

    en_jeu: dict[str, int] = {j: 0 for j in titulaires}  # joueur -> minute d'entrée en cours
    res.participe.update(titulaires)
    exclus_temp: set[str] = set()
    expulses: set[str] = set()

    def anomalie(code: str, minute: int, joueur: str | None, message: str) -> None:
        res.anomalies.append(Anomalie(code, minute, joueur, message))

    def borner(m: int) -> int:
        if m < 0:
            anomalie("minute_negative", m, None, f"minute {m} < 0, ramenée à 0")
            return 0
        if m > duree:
            anomalie("minute_hors_match", m, None, f"minute {m} > durée {duree}, ramenée à {duree}")
            return duree
        return m

    def sortir(j: str, m: int) -> None:
        debut = en_jeu.pop(j)
        if m > debut:
            res.intervalles.setdefault(j, []).append((debut, m))

    def entrer(j: str, m: int) -> None:
        en_jeu[j] = m
        res.participe.add(j)
        res.intervalles.setdefault(j, [])

    file: list[tuple[int, int, int, Evenement]] = []
    for seq, ev in enumerate(evenements):
        if ev.type in _ORDRE:
            heapq.heappush(file, (borner(ev.minute), _ORDRE[ev.type], seq, ev))
    seq = len(evenements)

    while file:
        m, _, _, ev = heapq.heappop(file)
        j = ev.sortant
        if ev.type == "remplacement":
            if j is not None:
                if j in en_jeu:
                    sortir(j, m)
                else:
                    anomalie(
                        "sortant_absent", m, j, "le joueur remplacé n'était pas sur le terrain"
                    )
            e = ev.entrant
            if e is None:
                anomalie("entrant_inconnu", m, None, "remplacement sans joueur entrant")
            elif e in expulses:
                anomalie("entrant_expulse", m, e, "un joueur expulsé ne peut pas revenir")
            elif e in en_jeu:
                anomalie("entrant_deja_en_jeu", m, e, "le joueur entrant était déjà sur le terrain")
            else:
                if e not in effectif:
                    anomalie("entrant_hors_feuille", m, e, "joueur entrant absent de la feuille")
                entrer(e, m)
        elif ev.type == "carton-rouge" and j is not None:
            expulses.add(j)
            exclus_temp.discard(j)
            if j in en_jeu:
                sortir(j, m)
        elif ev.type == "carton-blanc" and j is not None:
            if j in en_jeu:
                sortir(j, m)
                exclus_temp.add(j)
                retour = min(m + carton_blanc_minutes, duree)
                seq += 1
                heapq.heappush(
                    file, (retour, _ORDRE["retour"], seq, Evenement(retour, "retour", j))
                )
            else:
                anomalie("carton_blanc_hors_jeu", m, j, "carton blanc à un joueur hors du terrain")
        elif ev.type == "retour" and j is not None and j in exclus_temp:
            exclus_temp.discard(j)
            if j not in expulses and j not in en_jeu and m < duree:
                entrer(j, m)

    for j in list(en_jeu):
        sortir(j, duree)

    for j, iv in res.intervalles.items():
        res.minutes[j] = sum(b - a for a, b in iv)
        res.entree[j] = iv[0][0] if iv else None
        res.sortie[j] = iv[-1][1] if iv and iv[-1][1] < duree else None
    return res
