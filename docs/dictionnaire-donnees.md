# Dictionnaire de données

La base SQLite (`output/tempsdejeu.sqlite`, ou `output/demo/demo.sqlite` pour la démo) est reconstruite entièrement à chaque exécution à partir de `data/raw/`. Elle contient deux étages :

- les **tables de travail** (`stg_…`), copie fidèle des données brutes minimisées, sur lesquelles portent les contrôles d'unicité et d'exactitude ;
- les **tables finales**, après les décisions de qualité (doublons exclus, minutes bornées), qui alimentent le tableau de bord.

Sources : **CAL** = calendrier de l'équipe (`data/raw/calendrier.json`, API « matches » de epreuves.fff.fr) ; **FDM** = feuille de match (`data/raw/matchs/{ma_no}.json`, objet `donneesFormatees` embarqué dans la page du match) ; **CALC** = calculé par le programme ; **CONF** = `config/club.toml`.

## `joueurs`, une ligne par joueur du club

| Colonne | Type | Unité | Définition | Valeurs possibles | Source |
|---|---|---|---|---|---|
| joueur_id | TEXT (clé) | — | Pseudonyme stable : `J` + 10 premiers caractères hexadécimaux de SHA-256(sel secret local : identifiant FFF du joueur `inNo`) | `J0a1b2c3d4e` | CALC à partir de FDM `inNo` |
| nom | TEXT | — | Prénom et initiale du nom, jamais le nom complet | « Prénom N. » | FDM `prenom`, `nom` |

## `matchs`, une ligne par match d'une équipe senior du club

| Colonne | Type | Unité | Définition | Valeurs possibles | Source |
|---|---|---|---|---|---|
| ma_no | INTEGER (clé) | — | Numéro du match à la FFF | entier > 0 | CAL `maNo` |
| date | TEXT | date ISO | Jour du match (heure de Paris) | `2026-09-13` | CAL `date` |
| heure | TEXT | hh:mm | Heure du coup d'envoi | `15:00` | CAL |
| equipe | TEXT | — | Groupe du club concerné (code interne ; affiché « Groupe R2 », « Groupe R3 », « Groupe D1 », « Groupe D3 ») | S1, S2, S3, S4 | CONF (via l'identifiant d'équipe) |
| niveau | INTEGER | rang | Hiérarchie des équipes (1 = la plus haute) | 1 à 4 | CONF |
| competition_id | TEXT | — | Identifiant de la compétition | | CAL |
| competition_nom | TEXT | — | Nom de la compétition | « Régional 2 Poule B », « Coupe de France »… | CAL |
| competition_type | TEXT | — | Famille de compétition | Championnat, Coupe, Amical | CAL (`Autre` → Amical) |
| domicile | INTEGER | booléen | 1 si le club reçoit | 0, 1 | CAL |
| adversaire | TEXT | — | Nom du club adverse (personne morale, non personnel) | texte | CAL |
| buts_pour | INTEGER | buts | Buts marqués par le club (hors tirs au but) | 0 à 20, NULL si non joué | CAL |
| buts_contre | INTEGER | buts | Buts encaissés | 0 à 20, NULL si non joué | CAL |
| statut | TEXT | — | État du match | joué, à venir, reporté, forfait… | CAL |
| joue | INTEGER | booléen | 1 si le résultat est connu | 0, 1 | CAL |
| prolongation | INTEGER | booléen | 1 si prolongation | 0, 1 | CAL |
| tirs_au_but | INTEGER | booléen | 1 si séance de tirs au but | 0, 1 | CAL |
| duree | INTEGER | minutes | Durée de référence du match | 90 ou 120 | CALC (CONF `duree_match`, `duree_prolongation`) |
| feuille | INTEGER | booléen | 1 si la feuille de match a été lue | 0, 1 | CALC |
| url | TEXT | URL | Page de la feuille sur epreuves.fff.fr (version coachs seulement) | | FDM |

## `participations`, une ligne par joueur inscrit sur une feuille de match

| Colonne | Type | Unité | Définition | Valeurs possibles | Source |
|---|---|---|---|---|---|
| ma_no | INTEGER (clé) | — | Match | → `matchs.ma_no` | FDM |
| joueur_id | TEXT (clé) | — | Joueur | → `joueurs.joueur_id` | FDM |
| maillot | INTEGER | — | Numéro porté | 1 à 99 | FDM `maillot` |
| role | TEXT | — | Rôle au coup d'envoi | titulaire, remplacant | FDM `type` |
| participe | INTEGER | booléen | 1 si le joueur a foulé le terrain (titulaire, ou remplaçant entré en jeu) | 0, 1 | CALC |
| minutes | INTEGER | minutes | Minutes jouées : somme des intervalles de présence sur le terrain, temps additionnel exclu | 0 à `duree` | CALC (`minutes.py`) |
| entree | INTEGER | minute | Première entrée sur le terrain | 0 à `duree`, NULL si non entré | CALC |
| sortie | INTEGER | minute | Dernière sortie | 0 à `duree`, NULL si non entré | CALC |
| buts | INTEGER | buts | Buts attribués au joueur sur la feuille | ≥ 0 | FDM `momentsForts` |
| cj | INTEGER | cartons | Avertissements (cartons jaunes) | 0 à 2 | FDM |
| cr | INTEGER | cartons | Exclusions (cartons rouges, y compris second jaune) | 0, 1 | FDM |
| cb | INTEGER | cartons | Exclusions temporaires (cartons blancs, 10 min) | 0 à 2 | FDM |
| intervalles | TEXT | JSON | Périodes sur le terrain, `[[début, fin], …]` en minutes | `[[0,63],[80,90]]` | CALC |

## `evenements`, une ligne par fait de match

| Colonne | Type | Unité | Définition | Valeurs possibles | Source |
|---|---|---|---|---|---|
| ma_no | INTEGER | — | Match | → `matchs.ma_no` | FDM |
| minute | INTEGER | minute | Minute de l'événement, ramenée dans [0, duree] | 0 à 120 | FDM `minute` |
| minute_add | INTEGER | minute | Temps additionnel indiqué (« 90+3 » → 3), informatif | ≥ 0 ou NULL | FDM `minuteProlongation` |
| type | TEXT | — | Nature de l'événement | but, carton-jaune, carton-rouge, carton-blanc, remplacement | FDM `type` |
| camp | TEXT | — | Équipe concernée | club, adversaire | CALC (FDM `clubType`) |
| joueur_id | TEXT | — | Auteur ; pour un remplacement, le joueur **sortant**. NULL pour l'adversaire | pseudonyme | FDM |
| joueur2_id | TEXT | — | Pour un remplacement, le joueur **entrant** | pseudonyme ou NULL | FDM |

## `meta`, informations sur l'exécution

| Clé | Définition |
|---|---|
| date_reference | Date à laquelle les alertes et la fraîcheur sont calculées (aujourd'hui ; date fixe pour la démo) |
| derniere_collecte | Date et heure UTC de la dernière collecte (contrôle F1) |
| erreurs_collecte | Liste JSON des pages que la collecte n'a pas pu lire |
| fichiers_feuilles | Nombre de feuilles de match disponibles dans `data/raw/matchs/` |

## Tables de travail

| Table | Contenu | Contrôles qui les lisent |
|---|---|---|
| `stg_matchs` | calendrier tel que collecté, doublons compris | U1 |
| `stg_feuilles` | une ligne par feuille lue : adresse, date de collecte, match arrêté | |
| `stg_composition` | compositions brutes, doublons compris | U2, U3, E2 |
| `stg_evenements` | événements avec leur minute brute (non bornée) | E1 |
| `stg_anomalies` | situations impossibles rencontrées pendant le calcul des minutes (code, minute, joueur, message) | K1 |

## Fichier `joueurs.csv` (export pour Excel)

Encodé en UTF-8 avec BOM, séparateur `;`. Il contient une ligne par joueur et par groupe, **toutes compétitions confondues**. Les amicaux n'ayant pas de feuille publiée, cela revient en pratique aux matchs officiels.

| Colonne | Unité | Définition |
|---|---|---|
| joueur | — | « Prénom N. » |
| groupe | — | Groupe R2, Groupe R3, Groupe D1 ou Groupe D3 |
| feuilles | matchs | Nombre de feuilles de match où il est inscrit |
| matchs_joues | matchs | Feuilles où il a joué au moins une minute |
| titularisations | matchs | Feuilles où il était titulaire |
| entrees_en_jeu | matchs | Remplaçant entré en jeu |
| banc_non_utilise | matchs | Remplaçant resté sur le banc |
| minutes | minutes | Total des minutes jouées |
| buts, cartons_jaunes, cartons_rouges, cartons_blancs | nombre | Totaux |

## Indicateurs affichés dans le tableau de bord

| Indicateur | Définition |
|---|---|
| Temps de jeu (page d'un groupe) | minutes jouées dans le groupe ÷ minutes de tous les matchs officiels du groupe avec feuille |
| % du temps de ses matchs (fiche joueur) | minutes jouées ÷ somme des durées des matchs officiels où le joueur figure sur la feuille |
| 5 derniers matchs | minutes jouées à chacun des 5 derniers matchs du groupe avec feuille ; « B » = resté sur le banc |
| Dernier match joué | jours écoulés depuis son dernier match officiel joué, tous groupes confondus |
| Noyau | joueurs ayant joué au moins deux tiers des minutes possibles du groupe |
| Minutes par match joué (version joueurs) | minutes ÷ matchs joués |
| Matchs officiels | championnat et coupes : seul périmètre des statistiques |
| Matchs joués au-dessus | nombre de matchs de **championnat** joués dans les groupes supérieurs (« bloqué » au-delà du seuil) |
