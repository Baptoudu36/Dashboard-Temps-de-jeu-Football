# Journal des versions

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; versions [SemVer](https://semver.org/lang/fr/).

## [1.2.0] · 2026-12-16

Revue complète du projet avant la restitution (voir le journal de méthode, 16/12/2026).

### Modifié
- **Dépôt anonymisé** : aucun club réel n'est nommé (ni nom, ni numéros FFF, ni commune, ni écusson), y compris dans l'historique, réécrit. La démo met en scène le club fictif « FC STAPS », avec un écusson dessiné. Paquet et commande renommés `tempsdejeu`.
- Identité du vrai club déplacée dans `config/local.toml` (non versionné), lue seulement par `update`, `collect` et `build` ; ces commandes s'arrêtent si elle est incomplète.
- Saison fictive : une poule de 12 équipes imaginaires par groupe, calendrier aller-retour de 22 journées (avant : adversaire tiré au hasard à chaque match).
- `verifier-confidentialite.py` cherche aussi l'identité du vrai club dans les fichiers, la démo, tous les commits et leurs messages.

### Corrigé
- Règle du dernier match : quand le groupe supérieur joue la veille (R2 le samedi, R3 le dimanche), le tableau listait les joueurs de son match précédent ; il indique désormais que ce sont ceux du match à venir.
- « il y a -322 j » pour un match daté dans le futur (défaut K4) ; une date hors saison s'affiche avec son année.
- Badge « DÉMO » et date des données masqués sur téléphone.

### Documentation
- README relu contre le guide du cours : tableau « où trouver chaque attendu », badges CI et démo, version, limites et commande pour revenir à la version livrée.
- Fiche produit : version livrée, fraîcheur, source des règlements, information des joueurs signalée comme non faite.
- Dictionnaire de données aligné sur le modèle du cours (export `joueurs.csv` complet, configuration locale).

## [1.1.0] · 2026-12-16

Retours de l'utilisateur après la première version (voir le journal de méthode, 16/12/2026).

### Ajouté
- **Version joueurs** (`joueurs.html` / `dashboard-joueurs.html`) : « Mes stats », les groupes (résultats, buteurs, les plus présents), le club. Sans alertes de coach ni contrôles qualité ; le statut de suspension du joueur reste visible.
- Écusson officiel du club (plateforme FFF « Épreuves »), intégré dans les pages (retiré du dépôt en 1.2.0).
- Suspension après 3 avertissements dans une fenêtre de 10 matchs officiels (compteur remis à zéro après chaque déclenchement), ou après un carton rouge.
- Explication en langage courant de chaque contrôle qualité (ce qui manque, ce que ça change).

### Modifié
- Interface refaite, plus simple, en thème clair : une page Club, une page par groupe (effectif triable, part du temps de jeu, 5 derniers matchs, rotation repliée, résultats et prochains matchs), une page Données.
- Groupes affichés « Groupe R2 », « Groupe R3 », « Groupe D1 », « Groupe D3 » au lieu de S1 à S4.
- « Brûlés » remplacé par « Ne peut plus jouer en … » et « Bientôt bloqué en … ».
- Statistiques calculées sur les matchs officiels uniquement.
- Contrôle C1 (match sans feuille) limité aux matchs officiels : une feuille absente pour un amical est normale.
- Contrôle K2 : seule l'exclusion d'un joueur entré en jeu compte.
- Copie dans le dossier partagé : `temps-de-jeu-coachs.html` et `temps-de-jeu-joueurs.html`.

### Retiré
- Total des minutes du club et cumul de tous les joueurs.
- Onglets Rotation, Brûlés & circulation, thème sombre.

## [1.0.0] · 2026-12-13

### Ajouté
- Collecte automatique des calendriers et des feuilles de match des 4 équipes seniors sur epreuves.fff.fr. Elle utilise un navigateur Chrome visible, relit de façon incrémentale les feuilles de moins de 10 jours et minimise les données à la source.
- Calcul des minutes jouées : remplacements avec retours, cartons rouges, cartons blancs (10 min), prolongations.
- Base SQLite à deux étages (tables de travail puis tables finales) avec identifiants pseudonymisés et noms au format « Prénom N. ».
- 15 contrôles qualité SQL couvrant les 5 dimensions, avec leurs décisions, un rapport Markdown et l'onglet *Qualité*.
- Alertes : joueurs brûlés, règle du dernier match, cartons et suspensions, enchaînement, sous-utilisation.
- Tableau de bord HTML autonome aux couleurs du club, en thème clair et sombre, avec six onglets :
  - Accueil ;
  - Joueurs ;
  - Rotation ;
  - Brûlés & circulation ;
  - Matchs ;
  - Qualité.

  Il propose aussi des fiches joueur et match, l'export CSV et l'impression.
- Saison fictive reproductible (graine 42) avec un défaut injecté par contrôle ; commande `tempsdejeu demo`.
- 46 tests, CI GitHub Actions sur Linux, Windows et macOS, publication de la démo sur GitHub Pages.
- Mise à jour planifiée chaque lundi (launchd) et notification macOS.
- Script `verifier-confidentialite.py` : aucun nom réel dans le dépôt ni dans la démo publiée.
