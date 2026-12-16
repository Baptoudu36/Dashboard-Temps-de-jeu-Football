# Fiche produit · Temps de jeu

| | |
|---|---|
| **Nom** | Temps de jeu |
| **Utilisateur** | Les quatre coachs des groupes seniors masculins d'un club de football amateur (Groupe R2, Groupe R3, Groupe D1, Groupe D3) et le responsable sportif. Le club n'est pas nommé dans le dépôt (voir *Données personnelles*) ; la démo utilise un club fictif, le « FC STAPS ». Utilisateurs secondaires : les joueurs de ces groupes, avec une version qui leur est propre. |
| **Décision aidée** | Composer le groupe du week-end, en sachant : qui a peu joué et doit retrouver du temps de jeu ; qui ne peut plus descendre dans un groupe inférieur (seuil de matchs au-dessus, règle du dernier match) ; qui est suspendu ou à 1 carton de la suspension ; qui enchaîne trop de matchs. Pour les joueurs : suivre sa propre saison et celle de son groupe. |
| **Responsable** | Baptiste Augros (seul sur le projet) |
| **Version livrée** | 1.2.0 (étiquette git `v1.2.0`), saison 2026-2027 |
| **Adresse** | Dépôt : https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football · démo fictive : https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/ · version réelle : fichiers `temps-de-jeu-coachs.html` et `temps-de-jeu-joueurs.html` du dossier partagé du club |

## Promesse

- **Contenu (version coachs).** Une page par groupe et une page club. Pour chaque joueur, sur les matchs officiels :
  - matchs joués, titularisations, minutes et **part du temps de jeu** du groupe, ses 5 derniers matchs, date de son dernier match ;
  - numéros portés, buts, cartons jaunes, rouges et blancs ;
  - pour chaque match, la composition et une frise des présences.

  En tête de chaque page, les situations à regarder avant le prochain match (suspensions, règle du dernier match, groupes bloqués, peu de temps de jeu, enchaînement), puis l'état des 15 contrôles qualité expliqué en langage courant.
- **Contenu (version joueurs).** « Mes stats » (le joueur choisit son nom), les résultats et buteurs de chaque groupe, les chiffres du club. Ni alertes de coach, ni contrôles qualité.
- **Fraîcheur.** Le tableau porte sur les matchs publiés jusqu'à la date de collecte, affichée en haut de chaque page. Les données ont au plus 8 jours. La mise à jour est automatique chaque lundi à 8 h 30, le lendemain des matchs du week-end. Si la dernière collecte a plus de 8 jours, le contrôle F1 échoue et le voyant « Données du … » en haut à droite passe à l'orange.
- **Périmètre.** Les 4 équipes seniors masculines du club, saison 2026-2027, pour tous les matchs publiés sur epreuves.fff.fr : championnat, coupes et amicaux. Les statistiques portent sur les matchs officiels : la FFF ne publie pas les feuilles des amicaux, qui figurent seulement dans les résultats.

## Ce qui n'est pas garanti

- **Temps additionnel.** Une minute « 90+3 » compte pour 90. Les minutes sont donc un plancher, à ± 5 minutes par match.
- **Saisie de l'arbitre.** Le tableau ne vaut que ce que vaut la feuille de match informatisée. Une feuille tardive, incomplète ou erronée se répercute sur les chiffres. Les contrôles C1 à C4 et K1 à K4 la signalent sans la corriger.
- **Règlements.** Les alertes réglementaires (groupes bloqués, dernier match, suspensions) sont **indicatives**. Elles ne remplacent ni les règlements de la Ligue et du District ni les décisions de la commission de discipline : la sanction officielle peut différer du simple cumul de cartons, et le tableau de bord n'indique ni la durée ni la date d'effet d'une suspension.
- **Postes.** Les postes ne sont pas fournis, car la feuille de match ne donne que les numéros.
- **Autres équipes.** Les équipes de jeunes, féminines et de futsal ne sont pas couvertes.
- **Disponibilité.** Rien n'est garanti si le site de la FFF change de structure ou bloque la collecte. La collecte échoue alors en erreur et une notification prévient l'utilisateur, plutôt que de produire des chiffres faux.

## Sources

| Source | Adresse | Licence | Date de récupération |
|---|---|---|---|
| Calendrier et résultats des 4 équipes (FFF, plateforme « Épreuves ») | `https://epreuves.fff.fr/competition/club/{club}/equipe/{équipe}/resultat-calendrier` (identifiants du vrai club dans `config/local.toml`, non versionné) | Contenus FFF : réutilisation soumise à autorisation (conditions générales d'utilisation du site) | collecte hebdomadaire ; date exacte dans `data/raw/collecte.json` et en en-tête du tableau de bord |
| Feuilles de match (compositions, remplacements, buts, cartons) | `https://epreuves.fff.fr/competition/match/{maNo}-…` (données embarquées dans la page) | idem | idem ; chaque feuille garde son adresse et sa date de collecte |
| Règlements généraux FFF, art. 167 (participation en équipe inférieure) | `https://www.fff.fr` (Règlements généraux) | document public | principe général repris ; le texte 2026-2027 de la Ligue et du District n'a pas été confronté aux seuils (d'où des seuils indicatifs et réglables) |
| Écusson du vrai club (utilisé seulement par les vrais tableaux de bord, rangé dans `data/`, jamais versionné) | image affichée par la plateforme FFF « Épreuves » sur la page du club | emblème du club : usage interne au club | copié le 16/12/2026 |
| Écusson du club fictif « FC STAPS » (`assets/logo-club.png`) | dessiné pour la démo | MIT, comme le code | 16/12/2026 |

**Note sur la collecte.** Les conditions d'utilisation du site de la FFF n'autorisent pas l'extraction automatisée ni la réutilisation de ses contenus sans accord écrit. Le site bloque les requêtes directes (réponse 403) et les navigateurs sans fenêtre. Le produit pilote donc un vrai navigateur Chrome, avec fenêtre, comme le ferait un utilisateur qui consulte les pages. C'est un **contournement assumé**, décidé avec le commanditaire pour éviter toute saisie manuelle (voir le [journal](journal-methode.md)). Les précautions prises :

- les seules équipes du club, avec une pause de 2,5 s entre deux pages ;
- aucune technique de masquage (pas d'usurpation d'en-têtes ni de mode « furtif ») ;
- aucune API privée appelée directement ;
- aucune republication des données réelles : la démonstration publique utilise une saison fictive.

Pour un usage durable au-delà du cours, il faudrait demander l'accord du District ou de la FFF.

## Données personnelles (RGPD)

**Données personnelles : oui.** Les feuilles de match contiennent des données personnelles (prénom, nom, identifiant FFF du joueur) : le RGPD s'applique. **Pseudonymiser n'est pas anonymiser** : la version coachs reste un traitement de données personnelles.

| Question | Réponse |
|---|---|
| **Finalité** | Aider les coachs du club à gérer le temps de jeu et les contraintes réglementaires de leurs propres joueurs. Aucune autre finalité : pas d'évaluation individuelle ni de diffusion publique. |
| **Base légale** | Intérêt légitime du club (organisation sportive de ses équipes), sur des données déjà publiées par la FFF pour ces mêmes rencontres. Cette base suppose que les joueurs soient informés et puissent s'opposer au traitement : **cette information n'a pas encore été faite**. C'est une condition à remplir par le club avant tout usage au-delà du cours. |
| **Minimisation** | Pour les joueurs du club : prénom et initiale du nom (« Prénom N. »), jamais le nom complet. L'identifiant FFF est remplacé par un pseudonyme (`J` + 10 caractères d'un SHA-256 salé, avec un sel secret local). Ni date de naissance, ni licence, ni coordonnées. L'identité des joueurs adverses, les officiels, les dirigeants et le stade sont supprimés **dès la collecte** et ne sont jamais écrits sur le disque. **Le club lui-même n'est nommé nulle part dans le dépôt** (ni nom, ni numéro FFF, ni commune, ni écusson, ni dans l'historique) : avec le nom du club, les feuilles de match publiques suffiraient à retrouver les joueurs derrière les « Prénom N. » et les statistiques du journal. |
| **Accès** | Version coachs : le responsable du projet et les 4 coachs, via `temps-de-jeu-coachs.html` dans un dossier partagé privé. Version joueurs : les joueurs des 4 groupes, via `temps-de-jeu-joueurs.html` partagé séparément ; chaque joueur y voit aussi les matchs, buts et minutes des autres (comme sur les feuilles publiques de la FFF ; choix validé le 16/12/2026), mais ni les alertes, ni les remarques de temps de jeu. Évaluation du cours : l'enseignant voit les vrais tableaux de bord en direct lors de la restitution du 20/01/2027 et les reçoit en pièce jointe, par courriel, avec la consigne de ne pas les diffuser. Le dépôt GitHub public ne contient que du code et une saison fictive. **Modèle d'IA :** le développement se fait sur la saison fictive, et les données réelles ne sont vérifiées que par des scripts qui n'affichent que des comptes. Un écart a eu lieu le 16/12/2026 : l'assistant de code a vu des captures de la version réelle (noms « Prénom N. », statistiques). Voir le journal de méthode. |
| **Durée** | La saison en cours. En juillet, le dossier `data/` de la saison précédente est supprimé, sel compris. Sans le sel, les pseudonymes ne peuvent plus être reliés aux joueurs. |
| **Hébergement** | Sur l'ordinateur du responsable, en France (dossiers `data/` et `output/`, exclus de git par `.gitignore`), puis dans le dossier partagé choisi par le club. Le pays d'hébergement de ce dossier dépend du service choisi : préférer un service qui stocke les fichiers dans l'Union européenne. Aucun serveur propre au projet. |

Garde-fous techniques :

- le contrôle de non-régression `test_minimisation_supprime_adversaires_arbitres_et_stade` ;
- les dossiers `data/` et `output/` dans `.gitignore` ;
- une vérification avant chaque commit et publication (`scripts/verifier-confidentialite.py --historique`) : aucun vrai joueur ni le vrai club (nom, numéros FFF, identifiants d'équipes, commune, département) dans les fichiers suivis, la démo, aucun commit passé ni aucun message de commit ;
- l'identité du vrai club séparée de la démo : `config/local.toml`, lu seulement par les commandes réelles (test `test_demo_n_utilise_jamais_l_identite_du_vrai_club`).

## Risque qualité principal

**Une feuille de match incomplète ou incohérente produit des minutes fausses sans que personne ne s'en aperçoive.** Cela arrive par exemple quand l'arbitre oublie de saisir un remplacement, ou qu'un joueur sort sans être entré en jeu.

Parade :

- le calcul des minutes journalise chaque situation impossible ;
- le contrôle K2 vérifie, pour chaque match, que la somme des minutes de l'équipe vaut 11 × la durée du match, moins les exclusions ;
- les contrôles C1 à C3 signalent les feuilles manquantes ou incomplètes ;
- le match concerné est listé, avec ce que l'erreur change, dans l'onglet *Données* pour que le coach corrige mentalement.

Risque secondaire : un changement du site de la FFF qui casse la collecte. Parade : collecte en erreur explicite, notification, et contrôle de fraîcheur F1.

## Trois premières tâches

1. *(Baptiste)* Calculer les minutes jouées de façon fiable à partir des événements d'une feuille (remplacements, retours, cartons rouges et blancs), avec des tests sur les cas limites.
2. *(Baptiste)* Collecter automatiquement calendrier et feuilles des 4 équipes, minimiser les données à la source, et poser les contrôles qualité SQL avec une saison fictive qui injecte un défaut par contrôle.
3. *(Baptiste)* Construire le tableau de bord pour les coachs (page club, une page par groupe, page Données) et la version joueurs, puis planifier la mise à jour du lundi.
