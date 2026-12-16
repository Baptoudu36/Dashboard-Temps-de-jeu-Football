# Consignes pour les assistants de code (AGENTS.md)

Projet : tableau de bord du temps de jeu des seniors du FC STAPS. Python 3.12, uv, SQLite, Jinja2, Playwright.

## Commandes

- Installer : `uv sync --locked`. Si le chemin du projet contient « : », faire d'abord `export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/temps-de-jeu"`.
- Vérifier avant tout commit : `uv run ruff check . && uv run ruff format --check . && uv run pytest`, puis, si des données réelles existent, `uv run python scripts/verifier-confidentialite.py`
- Démo (aucun réseau) : `uv run tempsdejeu demo`. Démo propre en mode strict : `uv run tempsdejeu demo --sans-defauts --strict`.
- **Ne pas lancer** `tempsdejeu update` ou `tempsdejeu collect` sans demande explicite : ces commandes ouvrent Chrome et interrogent le site de la FFF.

## Règles à respecter

1. **Données personnelles.** Ne jamais versionner `data/`, `output/` ni `config/local.toml`. Ne jamais écrire de vrai nom de joueur dans le code, les tests, la documentation ou les messages de commit. Les tests et la démo utilisent `synthetic.py`, avec des données fictives.
2. **Minimisation à la source.** Toute nouvelle donnée collectée doit passer par `collect.minimiser_detail` / `minimiser_liste`. On ne garde ni l'identité des adversaires, ni les officiels, ni les dirigeants, ni le stade. Ne pas utiliser l'API `api-dofa`, qui expose les coordonnées des dirigeants.
3. **Collecte respectueuse.** Un seul navigateur visible, une pause d'au moins 2 s entre deux pages, pas d'usurpation d'en-têtes, pas de mode « furtif » ni d'appel direct aux API privées.
4. **Contrôles qualité.** Tout nouveau contrôle s'écrit en SQL dans `checks.py`, avec sa dimension, sa décision (corrigé, exclu ou signalé) et son « pourquoi ». Il faut aussi injecter le défaut correspondant dans `synthetic.injecter_defauts` et ajouter l'attendu dans `tests/test_checks.py`.
5. **Pas de valeur en dur.** Seuils, groupes (nom affiché, couleur) et logo se trouvent dans `config/club.toml`.
6. **Reproductibilité.** La démo est déterministe (graine 42, dates fixes) : `test_demo_de_bout_en_bout_et_reproductible` doit rester vert.
7. Documentation et messages en français. Les décisions notables vont dans `docs/journal-methode.md`.
8. **Version joueurs.** N'y ajouter aucune alerte de coach ni aucune donnée qualité : `payload_joueurs` retire ces informations, et `test_version_joueurs_sans_informations_reservees_aux_coachs` le vérifie.
9. **Pas de données réelles dans la conversation.** Ne jamais ouvrir, afficher ni capturer `data/`, `output/dashboard-*.html`, `output/joueurs.csv` ou la base réelle. Vérifier l'interface sur `output/demo/`. Sur les données réelles, n'utiliser que des scripts qui affichent des comptes.

## Carte du code

| Fichier | Rôle |
|---|---|
| `src/tempsdejeu/cli.py` | commandes `demo`, `update`, `collect`, `build` |
| `src/tempsdejeu/collect.py` | collecte Playwright et minimisation |
| `src/tempsdejeu/minutes.py` | calcul des minutes à partir des événements |
| `src/tempsdejeu/pipeline.py` | JSON brut → SQLite (tables de travail puis tables finales), pseudonymes |
| `src/tempsdejeu/checks.py` | 15 contrôles qualité SQL et rapport |
| `src/tempsdejeu/rules.py` | alertes (groupes bloqués, dernier match, suspensions, charge) |
| `src/tempsdejeu/dashboard.py` | données des pages, version joueurs filtrée (`payload_joueurs`), logo intégré, export CSV |
| `templates/_core.js`, `templates/_style.css` | socle commun aux deux pages (calculs, fiches joueur et match, style) |
| `templates/coachs.html.j2`, `templates/joueurs.html.j2` | version coachs (Club, un onglet par groupe, Données) et version joueurs |
| `src/tempsdejeu/synthetic.py` | saison fictive et défauts injectés |
