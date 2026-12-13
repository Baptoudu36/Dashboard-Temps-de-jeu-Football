# Journal des versions

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; versions [SemVer](https://semver.org/lang/fr/).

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
