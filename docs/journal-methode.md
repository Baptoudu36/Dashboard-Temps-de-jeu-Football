# Journal de méthode

## Décisions

| Date | Décision ou événement | Pourquoi | Qui |
|---|---|---|---|
| 13/12/2026 | Produit : tableau de bord du temps de jeu pour les coachs des 4 équipes seniors masculines (S1 R2, S2 R3, S3 D1, S4 D3) | C'est un club amateur que je connais de l'intérieur. Les coachs suivent aujourd'hui le temps de jeu « de tête ». La circulation des joueurs entre 4 équipes rend les règles des brûlés difficiles à suivre. | Baptiste |
| 13/12/2026 | Collecte 100 % automatique sur epreuves.fff.fr, sans fichier à télécharger | Exigence du commanditaire (moi, au nom des coachs) : aucune saisie ni manipulation de fichiers chaque semaine | Baptiste |
| 13/12/2026 | Piloter un vrai Chrome **avec fenêtre** (Playwright) | Les requêtes directes (curl) et Chrome sans fenêtre reçoivent un 403 (protection anti-robots). Un navigateur visible se comporte comme un utilisateur qui consulte les pages. Contournement assumé et documenté dans la fiche produit. | Baptiste, proposé par l'IA |
| 13/12/2026 | Parcourir le calendrier mois par mois en cliquant les flèches, et intercepter les réponses que la page reçoit | L'API de liste des matchs refuse les appels directs (en-tête dérivé d'un jeton). Je ne voulais pas reconstruire ce jeton, ce qui aurait été un vrai contournement de sécurité. | Baptiste |
| 13/12/2026 | Lire la feuille de match dans le JSON embarqué dans la page (`ng-state`) | Une seule page par match, données structurées (composition, remplacements, cartons avec minute) : plus fiable que lire le texte affiché | IA, validé par Baptiste |
| 13/12/2026 | Minimiser **dès la collecte** : seule la composition du club est gardée ; adversaires, arbitres, délégués et stade sont supprimés avant écriture sur disque | Minimisation RGPD : ce qui n'est pas collecté ne peut pas fuiter | Baptiste |
| 13/12/2026 | Noms au format « Prénom N. », identifiant FFF remplacé par un SHA-256 salé (sel local hors dépôt) | Choix du commanditaire : jamais le nom complet. Le sel empêche de retrouver l'identifiant FFF à partir du pseudonyme. | Baptiste |
| 13/12/2026 | Dépôt public et démo en ligne avec une **saison fictive** générée (graine 42), jamais avec les vraies données | Le cours interdit les données personnelles dans le dépôt et son historique. Une saison fictive rend aussi le projet relançable sans réseau et sans Chrome. | Baptiste |
| 13/12/2026 | Injecter dans la saison fictive un défaut par contrôle qualité | Prouver que chaque contrôle détecte bien ce qu'il prétend détecter (test automatique : chaque défaut est trouvé exactement une fois) | IA, validé par Baptiste |
| 13/12/2026 | 15 contrôles SQL couvrant les 5 dimensions, chacun avec une décision (corrigé, exclu ou signalé) | Méthode du cours : zéro ligne = succès, chaque défaut traité explicitement | Baptiste |
| 13/12/2026 | Temps additionnel ignoré (« 90+3 » = 90) | La FFF ne publie pas la durée réelle des matchs. Compter le temps additionnel seulement pour les joueurs qui ont un événement après 90 créerait des écarts injustes. | Baptiste |
| 13/12/2026 | Numéros seulement, aucun poste déduit | Choix du commanditaire : un numéro ne dit pas où joue un joueur, surtout en District | Baptiste |
| 13/12/2026 | Alerte « brûlés » limitée aux joueurs qui ont déjà joué au niveau inférieur concerné | La première version listait 45 joueurs dans la démo, dont tous les titulaires de S1 : trop de bruit pour un coach. Après filtre : 11. | Baptiste, après revue de l'écran |
| 13/12/2026 | Seuils réglementaires dans `config/club.toml`, présentés comme « indicatifs » | Les règlements de la Ligue et du District 2026-2027 peuvent différer de l'article 167 général. Le coach doit pouvoir ajuster sans toucher au code. | Baptiste |
| 13/12/2026 | Mise à jour automatique le lundi 8 h 30 (launchd), plus une commande manuelle | Les matchs ont lieu le week-end. Le lundi matin, les feuilles sont en général validées. | Baptiste |
| 13/12/2026 | Tableau de bord = **un seul fichier HTML** autonome (pas de serveur) | Les coachs l'ouvrent depuis un dossier partagé ou une pièce jointe, même hors ligne. Rien à héberger, donc rien à sécuriser côté serveur. | Baptiste |
| 13/12/2026 | Couleurs du club (jaune et noir, étoile) et palette des 4 équipes vérifiée par un validateur de daltonisme | Identité du club, lisibilité pour tous (palette claire validée ; le thème sombre a été retiré le 16/12 pour simplifier) | IA, validé par Baptiste |
| 13/12/2026 | Build backend passé de uv_build à hatchling ; environnement uv placé hors du projet | Mon dossier contient « : » (« 2026 : 2027 »), refusé par uv. Le changement de backend n'a pas suffi : la vraie solution est `UV_PROJECT_ENVIRONMENT`, documentée dans le README. | Baptiste |
| 16/12/2026 | Interface refaite : une page Club, une page par groupe, une page Données ; thème clair ; moins de blocs | Retour utilisateur : trop de carrés, de notions et de texte ; métriques sans intérêt (total des minutes du club, cumul de tous les joueurs). Le coach a besoin de constats exploitables pour **son** groupe. | Baptiste |
| 16/12/2026 | Groupes nommés « Groupe R2 », « Groupe R3 », « Groupe D1 », « Groupe D3 » à l'écran ; codes S1 à S4 gardés en interne | Vocabulaire du club. Ne pas changer les codes évite de toucher à la base et aux tests. | Baptiste |
| 16/12/2026 | « Brûlé » remplacé par « Ne peut plus jouer en D1 » / « Bientôt bloqué en D1 : encore 2 matchs au-dessus possibles » | Le terme et le statut « attention » étaient flous et mélangés avec d'autres alertes (« fourre-tout »). Une phrase dit maintenant ce que le coach ne peut pas faire. | Baptiste |
| 16/12/2026 | Suspension après 3 avertissements dans une fenêtre de 10 matchs officiels (compteur remis à zéro), ou après un rouge ; le joueur n'est plus « suspendu » dès qu'il a rejoué | Demande explicite : afficher la suspension dès le 3e jaune en 10 matchs. La durée et la date d'effet relèvent de la commission : non affichées plutôt qu'inventées. | Baptiste |
| 16/12/2026 | Statistiques sur les matchs officiels seulement ; contrôle C1 limité aux officiels | Les feuilles des amicaux ne sont jamais saisies : leur absence est normale (confirmé par Baptiste). Le contrôle C1 signalait un amical, ce qui était du bruit. | Baptiste |
| 16/12/2026 | Chaque contrôle qualité expliqué en langage courant (« ce qui manque », « ce que ça change ») dans l'onglet Données | L'onglet Qualité, avec ses codes et ses dimensions, n'était pas compréhensible par un coach. Les codes restent dans `rapport-qualite.md` pour le correcteur. | Baptiste |
| 16/12/2026 | Écusson officiel du club, copié depuis l'image affichée par la plateforme FFF, au lieu du logo redessiné | Le logo synthétique ne ressemblait pas à celui du club. Image intégrée dans la page (pas d'appel réseau). | Baptiste |
| 16/12/2026 | Deuxième tableau de bord, pour les joueurs : « Mes stats », les groupes, le club | Demande du commanditaire. Organisation différente : le joueur cherche **sa** saison d'abord. Sans les alertes de coach (peu de temps de jeu, règles de participation) ni la qualité des données, pour ne pas exposer de jugement sur un joueur aux autres. | Baptiste |
| 16/12/2026 | **Événement :** pendant la vérification à l'écran de la nouvelle interface, l'assistant de code a reçu des captures de la version **réelle** (noms au format « Prénom N. », minutes, buts, cartons) | Écart avec la règle du cours : aucune donnée personnelle ne doit être envoyée à un modèle. Les noms étaient pseudonymisés, mais pseudonymiser n'est pas anonymiser. | Constaté par Baptiste et l'assistant lors de la relecture des exigences |
| 16/12/2026 | Désormais, les vérifications visuelles se font **sur la démo uniquement** ; les données réelles ne sont contrôlées que par des scripts qui n'affichent que des comptes (`verifier-confidentialite.py`, contrôles) ; règle ajoutée à `AGENTS.md` | Corriger l'écart à la source plutôt que compter sur la vigilance | Baptiste |
| 16/12/2026 | Vérification de tout l'historique git (tous les commits) contre la liste des vrais joueurs : aucun « Prénom N. » réel, aucun nom complet, aucun fichier de `data/` ou `output/` jamais commité. Seule correspondance : un nom de club adverse fictif de la démo qui est aussi un nom commun, sans lien avec la personne | Indispensable n° 4 du cours : rien dans le dépôt **ni dans son historique**. Option `--historique` ajoutée au script pour refaire ce contrôle avant chaque publication. | Baptiste |
| 16/12/2026 | Travail seul : pas de relecture par un autre membre ni de pull requests jusqu'ici ; commits directs sur `main`, un par étape, avec un message qui dit ce qui change | La fiche « Collaborer sur GitHub » suppose un groupe. Une relecture croisée est impossible ; la CI et les tests jouent le rôle de garde-fou. | Baptiste |
| 16/12/2026 | Version en cours : **1.1.0** (`pyproject.toml`, fiche produit, `CHANGELOG.md`). Elle sera marquée par une étiquette git et une release GitHub au moment de la publication ; notes de version prêtes dans `docs/notes-de-version.md` | Fiche « Publier une version » : le 20 janvier, l'enseignant et le groupe qui relance doivent regarder le même état du code | Baptiste |
| 16/12/2026 | Dépôt rendu public : https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football ; démo en ligne sur GitHub Pages | Indispensables n° 1 et 2 du cours. Publication faite avec GitHub Desktop, après vérification de tout l'historique (`verifier-confidentialite.py --historique`). Les commits portent mon adresse étudiante. | Baptiste |
| 16/12/2026 | Dans la version joueurs, chacun voit aussi les matchs, buts et minutes des autres | Ces informations figurent déjà sur les feuilles de match publiques de la FFF ; les classements de buteurs et des plus présents font partie de la vie du groupe. Restent réservés aux coachs : peu de temps de jeu, charge, règles de participation. Pas de classement des cartons. | Baptiste |

## Usage de l'IA (Claude, assistant de code)

| Ce que j'ai demandé | Ce que j'ai gardé | Ce que j'ai rejeté ou corrigé, et pourquoi |
|---|---|---|
| Trouver comment récupérer automatiquement les feuilles de match | La lecture du JSON embarqué dans les pages de match, puis le parcours du calendrier par clics | **Rejeté :** imiter un navigateur avec curl et de faux en-têtes, ou utiliser un mode « furtif » (techniques d'évasion). **Rejeté :** reconstruire le jeton de l'API de liste (contournement d'une protection). **Rejeté :** l'API `api-dofa`, qui expose les coordonnées personnelles des dirigeants, hors finalité. |
| Écrire le calcul des minutes | La file d'événements, la gestion des retours de joueurs, le carton blanc avec retour automatique et le journal des anomalies | J'ai ajouté les cas propres au District : remplacements libres avec retour, carton blanc de 10 minutes dans le District. J'ai fait écrire un test pour chaque cas limite. |
| Proposer des contrôles qualité | Les 15 contrôles et le principe « un défaut injecté par contrôle » | J'ai fait corriger un générateur qui supprimait une feuille avant de l'utiliser (KeyError). Le défaut C2 retire un titulaire **non impliqué** dans un événement, pour ne pas déclencher K1 en même temps : chaque défaut ne touche que son contrôle. |
| Proposer des fonctionnalités | Brûlés, règle du dernier match, cartons, charge et fiche match visuelle (choisis dans une liste) | **Rejeté :** déduire le poste à partir du numéro (faux en District). **Rejeté :** publier la démo avec les vraies données « puisqu'elles sont publiques » : publiques ne veut pas dire réutilisables. |
| Concevoir le tableau de bord | Structure en onglets, matrice de rotation, frise de match | J'ai demandé de réduire le bruit des alertes (brûlés) et de replier les listes au-delà de 5. J'ai fait corriger des débordements visuels (frise, chiffres du bilan) après vérification à l'écran. |
| Refaire l'interface après mes retours (16/12) | Pages par groupe, constats calculés, phrases simples pour les règles, version joueurs | J'ai demandé de ne rien inventer : la durée d'une suspension n'est pas affichée faute de source. Corrigé après vérification à l'écran : la règle du dernier match est regroupée par match (date, adversaire), les scores des matchs à venir n'affichent plus « 0 – 0 », et un bug de la version joueurs (page blanche : une fonction portait le nom d'une variable réservée du navigateur) a été trouvé et corrigé, puis couvert par un test. |
| Rédiger la documentation | Structure et premier jet | Relu et corrigé : claims vérifiés contre le code (clés de `meta`, définition du « % du temps possible »), ton et précision des limites réglementaires. |

L'IA a été utile pour aller vite sur le code et pour proposer des contrôles. Les choix de périmètre, de données personnelles et de collecte sont les miens. Les affirmations de l'IA ont été vérifiées sur le site de la FFF, dans le code ou par les tests.

## Données réelles : premier passage (13/12/2026)

Première collecte complète : 86 matchs au calendrier des 4 équipes, dont 47 joués. 47 pages de match ont été lues en 252 secondes, sans aucune erreur, et 46 feuilles exploitables en sont sorties. Au total : 89 joueurs inscrits, 84 utilisés. **Premier résultat : 10 contrôles réussis sur 15.** Chaque défaut a été examiné, sur les numéros de maillot uniquement :

| Contrôle | Constat | Origine | Décision |
|---|---|---|---|
| C1 (1) | Un match de S1 d'août sans composition publiée | feuille FFF incomplète | signalé : ses minutes manquent, à savoir |
| C3 (3) | 3 matchs de S4 où les buts du club n'ont pas de buteur | saisie incomplète, fréquente en District | signalé |
| C4 (6) | 6 **amicaux** d'août toujours « à venir » | la FFF ne saisit presque jamais le résultat des amicaux | **contrôle corrigé** : C4 ne porte plus que sur les matchs officiels. Un défaut qui revient chaque semaine sans action possible n'est que du bruit. Le défaut injecté de la démo devient un match de coupe. |
| K1 (2) | S3 : un même joueur est remplacé deux fois ; S4 : carton blanc à une personne absente de la composition (probablement un dirigeant) | erreurs de saisie de la feuille | signalé ; les minutes sont calculées au mieux |
| K2 (2 → 1) | S3 : 995 minutes au lieu de 990 (conséquence du double remplacement) ; S4 : 990 au lieu de 980 | 1 vrai défaut + **1 faux positif de mon contrôle**, qui retirait 10 minutes pour un carton blanc donné à quelqu'un qui n'était pas sur le terrain | **contrôle corrigé** : seules les exclusions de joueurs ayant participé au match réduisent le temps attendu |

**Après correction : 11 contrôles réussis sur 15.** Les défauts restants sont de vraies lacunes des feuilles de match, signalées aux coachs. Le 16/12, C1 a été limité aux matchs officiels (ce match d'août était un amical, dont la feuille n'est jamais publiée) : **12 contrôles réussis sur 15** (restent C3 ×3, K1 ×2, K2 ×1).

Autres constats :

- aucun joueur n'est revenu en jeu après être sorti, aucune prolongation ;
- types d'événements rencontrés : remplacement, but, carton jaune, rouge et blanc, ce qui confirme le choix de gérer le carton blanc ;
- alertes au 13/12 (première version) :
  - 12 joueurs proches du seuil des brûlés ;
  - 3 équipes concernées par la règle du dernier match ;
  - 20 joueurs à surveiller pour les cartons ;
  - 1 joueur sous-utilisé.
- mêmes données avec les règles du 16/12 : 4 suspendus et 11 à 1 carton de la suspension (la fenêtre de 10 matchs et la remise à zéro réduisent le bruit), 25 joueurs qui ne peuvent pas descendre au prochain match (3 groupes), 13 situations « bientôt bloqué », aucun joueur bloqué, 1 joueur avec peu de temps de jeu.

Vérification de confidentialité : **3 noms fictifs de la démo publique coïncidaient par hasard avec de vrais joueurs** (« Prénom N. » identiques), et 22 prénoms fictifs sur 79 existaient dans l'effectif. J'ai remplacé ces prénoms par des prénoms absents de l'effectif, en gardant la taille de la liste pour que la démo reste identique. Le script `scripts/verifier-confidentialite.py` est maintenant lancé avant chaque commit : il compare les vrais joueurs (données locales) aux fichiers publiables et échoue sur tout nom réel.

Leçon : **les données réelles ont révélé un faux positif** que la saison fictive ne pouvait pas montrer, car je n'avais pas imaginé un carton blanc donné à un non-joueur. La démo prouve qu'un contrôle détecte ce qu'il doit détecter ; seule la confrontation au réel montre qu'il ne détecte *que* cela.

## Ce que je referais autrement

- **Demander l'accord du District dès le départ.** Il existe peut-être un export officiel, ce qui supprimerait le risque lié aux CGU et la fragilité de la collecte, qui dépend de la structure du site.
- **Commencer par la saison fictive et les contrôles**, avant même la collecte. C'est ce qui a le plus sécurisé le projet : tests reproductibles, aucune donnée personnelle en jeu pendant le développement.
- **Choisir un dossier de travail sans caractères spéciaux.** Le « : » de mon chemin m'a coûté du temps.
- **Montrer plus tôt une maquette aux coachs.** Le filtre des brûlés n'a été ajusté qu'en voyant l'écran, et la première interface a dû être refaite après le retour du 16/12 (trop d'éléments, vocabulaire flou). Une maquette sur papier avec un coach, dès la première semaine, aurait évité ces allers-retours.
