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

## 2. Joueurs bloqués dans un groupe inférieur (« brûlés », principe de l'article 167 des Règlements généraux FFF)

Un joueur qui a disputé **plus de 10 matchs de championnat** avec une ou plusieurs équipes supérieures ne peut plus jouer en championnat avec une équipe inférieure.

- Comptage : les matchs de **championnat** où le joueur est entré en jeu (titulaire, ou remplaçant entré). Les matchs où il est resté sur le banc ne comptent pas, de même que les coupes et les amicaux.
- Pour un groupe, on additionne les matchs joués dans tous les groupes au-dessus. Exemple : pour le Groupe D1, ce sont les matchs en R2 et en R3.
- Affichage (version coachs) : « Bientôt bloqué en D1 » à partir de 7 matchs (`brule_alerte_a_partir_de`), avec le nombre de matchs au-dessus encore possibles ; « Ne peut plus jouer en D1 » au-delà de 10 (`brule_seuil_matchs`). Le mot « brûlé », jugé peu clair par l'utilisateur (16/12/2026), n'apparaît plus à l'écran.
- Seuls les joueurs qui ont **déjà joué cette saison dans le groupe inférieur** sont signalés. Sinon, tous les titulaires du Groupe R2 apparaîtraient chaque semaine sans que l'information soit utile (voir le journal, 13/12/2026).
- Codes internes : les groupes s'appellent S1 (R2), S2 (R3), S3 (D1) et S4 (D3) dans la base et la configuration ; seuls les noms « Groupe R2 »… sont affichés.

## 3. Règle du dernier match

Un joueur entré en jeu lors du **dernier match de championnat** d'une équipe supérieure ne peut pas jouer avec une équipe inférieure, sauf si l'équipe supérieure joue le même jour ou le lendemain.

Le tableau de bord traite le **prochain match** de chaque groupe inférieur (date et adversaire), rubrique « Ne peuvent pas descendre au prochain match » :

- si l'équipe supérieure joue un match officiel le même jour ou le lendemain, rien n'est signalé ;
- si son dernier match de championnat avant cette date est **déjà joué**, les joueurs entrés en jeu sont listés (seulement ceux qui ont déjà joué à ce niveau ou plus bas cette saison) ;
- s'il est **encore à jouer** (cas courant : R2 le samedi, R3 le dimanche), les joueurs ne sont pas encore connus : le tableau affiche « les joueurs qui joueront avec le groupe R2 le sam. 19 déc. » au lieu de lister, à tort, ceux du match précédent. Ce cas a été corrigé le 16/12/2026 après la revue complète du projet.

## 4. Cartons et suspensions (barème disciplinaire usuel, indicatif)

Les matchs officiels joués par le joueur (championnat et coupes) sont parcourus dans l'ordre chronologique :

| Statut affiché | Condition |
|---|---|
| **Suspendu** | 3 avertissements (`avertissements_seuil`) dans une fenêtre de 10 matchs (`avertissements_fenetre_matchs`), **ou** un carton rouge. Le déclenchement doit avoir eu lieu lors de son **dernier match joué**, il y a 45 jours au plus (`suspension_recente_jours`). |
| **À 1 carton de la suspension** | 2 avertissements sur ses 10 derniers matchs |

- Après un déclenchement, le compteur d'avertissements repart de zéro.
- Si le joueur a rejoué depuis, on considère la suspension purgée : il n'est plus affiché comme suspendu.
- Le tableau de bord n'invente ni la durée ni la date d'effet de la suspension : elles sont notifiées par la commission de discipline du District ou de la Ligue. La version joueurs affiche seulement « Suspendu : vois avec ton coach ».

## 5. Charge et temps de jeu

| Alerte | Condition (à la date de référence) |
|---|---|
| Enchaînement | au moins 2 matchs joués **et** au moins 150 minutes sur les 7 derniers jours |
| Sous-utilisé | au moins 3 feuilles de match sur les 28 derniers jours **et** moins de 20 % des minutes possibles sur ces feuilles |

Ces alertes ne disent pas quoi faire. Elles attirent l'attention du coach sur un joueur qui risque la fatigue ou la démotivation.

## 6. Statistiques affichées

- **Temps de jeu** (page d'un groupe) : minutes jouées dans le groupe ÷ minutes de tous les matchs officiels du groupe avec feuille. C'est l'indicateur central pour le coach : il compare les joueurs entre eux, quel que soit le nombre de matchs.
- **5 derniers matchs** : minutes jouées à chacun des 5 derniers matchs du groupe avec feuille ; « B » si le joueur est resté sur le banc ; case vide s'il n'était pas sur la feuille.
- **Noyau** : joueurs ayant joué au moins deux tiers des minutes possibles du groupe.
- Ne sont plus affichés (retour utilisateur du 16/12/2026) : le total des minutes jouées par le club et le cumul de tous les joueurs, sans intérêt pour une décision.

## 7. Ce que le produit ne fait pas

- Il ne déduit pas de poste à partir du numéro.
- Il ne tient pas compte des licences, des mutations ni des dates de qualification. Ces données ne figurent pas sur la feuille de match publique.
- Il ne remplace pas la vérification des règlements 2026-2027 de la Ligue régionale et du District, qui peuvent prévoir des dispositions particulières : nombre de mutés, dernières journées, équipes réserves.
