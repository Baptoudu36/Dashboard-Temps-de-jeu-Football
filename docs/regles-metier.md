# Règles métier

Tous les seuils se trouvent dans `config/club.toml`, section `[regles]`. Les modifier ne demande aucune modification du code.

## 1. Minutes jouées (`src/tempsdejeu/minutes.py`)

Le match est rejoué événement par événement, dans l'ordre des minutes :

| Situation | Effet |
|---|---|
| Titulaire | sur le terrain de la minute 0 jusqu'à sa sortie |
| Remplacement à la minute *m* | le sortant quitte le terrain à *m* et l'entrant y entre à *m*. Un joueur sorti peut revenir : c'est fréquent en District, où les remplacements sont libres. |
| Carton rouge à la minute *m* | sortie définitive : le joueur ne peut plus revenir et l'équipe joue à 10 |
| Carton blanc à la minute *m* | sortie de *m* à *m* + 10, puis retour automatique (si le match dure encore) |
| Fin du match | 90 minutes, 120 en cas de prolongation. Le temps additionnel est ignoré : « 90+3 » compte pour 90. |
| Remplaçant entré à la dernière minute | 0 minute jouée, mais il compte comme ayant **joué le match** (participation) |

Les situations impossibles ne bloquent pas le calcul. Elles sont journalisées dans `stg_anomalies`, puis remontées par le contrôle K1 :

- sortie d'un joueur qui n'est pas sur le terrain ;
- entrée d'un joueur déjà en jeu, absent de la feuille ou expulsé ;
- carton blanc donné à un joueur hors du terrain.

Une minute hors du match est ramenée dans [0, durée] (contrôle E1, décision « corrigé »).

**Garde-fou :** pour chaque match, la somme des minutes des joueurs doit valoir 11 × la durée du match, moins le temps perdu sur exclusion (rouge : de la minute de l'exclusion à la fin du match ; blanc : 10 minutes). Le contrôle K2 vérifie cette égalité.

## 2. Joueurs « brûlés » (principe de l'article 167 des Règlements généraux FFF)

Un joueur qui a disputé **plus de 10 matchs de championnat** avec une ou plusieurs équipes supérieures ne peut plus jouer en championnat avec une équipe inférieure.

- Comptage : les matchs de **championnat** où le joueur est entré en jeu (titulaire, ou remplaçant entré). Les matchs où il est resté sur le banc ne comptent pas, de même que les coupes et les amicaux.
- Pour l'équipe S*k*, on additionne les matchs joués dans toutes les équipes de niveau inférieur à *k*. Exemple : pour S3, ce sont les matchs en S1 et en S2.
- Statuts : « attention » à partir de 7 matchs (`brule_alerte_a_partir_de`), puis « brûlé » au-delà de 10 (`brule_seuil_matchs`).
- Seuls les joueurs qui ont **déjà joué cette saison au niveau de l'équipe inférieure** sont signalés. Sinon, tous les titulaires de S1 apparaîtraient chaque semaine sans que l'information soit utile (voir le journal, 13/12/2026).

## 3. Règle du dernier match

Un joueur entré en jeu lors du **dernier match de championnat** d'une équipe supérieure ne peut pas jouer avec une équipe inférieure, sauf si l'équipe supérieure joue le même jour ou le lendemain.

Le tableau de bord liste, pour le **prochain match** de chaque équipe inférieure, les joueurs concernés. Seuls sont retenus ceux qui ont déjà joué à ce niveau ou plus bas cette saison.

## 4. Cartons et suspensions (barème disciplinaire usuel, indicatif)

| Statut | Condition |
|---|---|
| carton rouge récent | carton rouge lors du dernier match officiel du joueur, il y a 21 jours au plus |
| suspension probable | 3 avertissements (`avertissements_seuil`) ou plus sur ses 10 derniers matchs officiels (`avertissements_fenetre_matchs`) |
| attention | 2 avertissements sur cette fenêtre : le prochain carton entraîne la suspension |

Matchs officiels : championnat et coupes. La date d'effet et la durée réelle d'une suspension sont fixées par la commission de discipline. Le tableau de bord n'en tient pas compte.

## 5. Charge et temps de jeu

| Alerte | Condition (à la date de référence) |
|---|---|
| Enchaînement | au moins 2 matchs joués **et** au moins 150 minutes sur les 7 derniers jours |
| Sous-utilisé | au moins 3 feuilles de match sur les 28 derniers jours **et** moins de 20 % des minutes possibles sur ces feuilles |

Ces alertes ne disent pas quoi faire. Elles attirent l'attention du coach sur un joueur qui risque la fatigue ou la démotivation.

## 6. Ce que le produit ne fait pas

- Il ne déduit pas de poste à partir du numéro.
- Il ne tient pas compte des licences, des mutations ni des dates de qualification. Ces données ne figurent pas sur la feuille de match publique.
- Il ne remplace pas la vérification des règlements 2026-2027 de la Ligue régionale et du District, qui peuvent prévoir des dispositions particulières : nombre de mutés, dernières journées, équipes réserves.
