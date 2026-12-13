# Temps de jeu · FC STAPS

Tableau de bord du **temps de jeu des quatre équipes seniors masculines du FC STAPS**, construit automatiquement à partir des feuilles de match publiées par la FFF.

Pour chaque joueur : minutes jouées, titularisations, entrées en jeu, banc non utilisé, numéros portés, buts et cartons. Ces chiffres sont croisés avec des alertes utiles aux coachs :

- joueurs « brûlés » (art. 167 des Règlements généraux FFF) ;
- règle du dernier match ;
- suspensions à surveiller ;
- enchaînement des matchs ;
- joueurs sous-utilisés.

Projet réalisé pour le cours *Démarche qualité* (M2, Simon Bastide), en suivant le [guide du cours](https://simide.github.io/quality-approach-guide/fr/).

| | |
|---|---|
| **Pour qui** | les coachs des seniors 1 à 4 et le responsable sportif |
| **Décision aidée** | composer les équipes du week-end : qui peut jouer où, qui manque de temps de jeu, qui risque une suspension |
| **Fraîcheur** | mise à jour automatique chaque lundi à 8 h 30, ou à la demande |
| **Démo en ligne** | publiée par GitHub Pages à partir d'une saison **fictive** (voir plus bas) |

![Aperçu du tableau de bord (données fictives)](docs/apercu.png)

## Lancer la démonstration (2 commandes, aucune donnée personnelle)

Prérequis : [uv](https://docs.astral.sh/uv/getting-started/installation/), qui installe lui-même Python 3.12.

```bash
uv sync --locked
uv run tempsdejeu demo
```

Ouvrez ensuite `output/demo/index.html` dans un navigateur.

La démonstration génère une saison **fictive mais réaliste** (graine fixe : le résultat est identique à chaque exécution), avec des joueurs et des adversaires inventés. Un défaut est injecté exprès pour chaque contrôle qualité : le rapport affiché dans le terminal montre que chaque contrôle le détecte.

| Commande | Effet |
|---|---|
| `uv run tempsdejeu demo` | saison fictive avec défauts injectés → `output/demo/` |
| `uv run tempsdejeu demo --sans-defauts --strict` | saison fictive propre ; code de sortie 1 si un contrôle échoue |
| `uv run pytest` | 46 tests (calcul des minutes, contrôles, règles, collecte, chaîne complète) |
| `uv run ruff check . && uv run ruff format --check .` | style du code |

Les sorties : `index.html` (tableau de bord autonome, un seul fichier), `rapport-qualite.md`, `joueurs.csv` (ouvrable dans Excel) et `demo.sqlite`.

> **Chemin contenant « : »**. uv refuse un dossier de projet dont le chemin contient deux-points (par exemple `Master 2 - 2026 : 2027`). Dans ce cas, placez l'environnement ailleurs avant toute commande :
> `export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/temps-de-jeu"`

## Utilisation réelle (version coachs)

```bash
uv run tempsdejeu update          # collecte FFF + construction → output/dashboard-coachs.html
uv run tempsdejeu update --refresh  # relit toutes les feuilles de match, pas seulement les récentes
uv run tempsdejeu build           # reconstruit sans recollecter (à partir de data/raw)
```

`update` ouvre une fenêtre **Google Chrome** visible : le site de la FFF refuse les navigateurs sans fenêtre. Le programme parcourt alors le calendrier de chaque équipe mois par mois et lit les feuilles de match. Il faut compter 3 à 5 minutes la première fois, puis moins d'une minute, car seules les feuilles récentes sont relues. Si Chrome n'est pas installé, mettez `navigateur = "chromium"` dans `config/club.toml` et lancez `uv run playwright install chromium`.

**Mise à jour automatique chaque lundi** (macOS) :

```bash
./scripts/planifier-lundi.sh install   # aussi : status, now, uninstall
```

Une notification macOS indique ensuite le résultat de chaque mise à jour. Pour copier automatiquement le tableau de bord dans un dossier partagé avec les coachs (iCloud Drive, Google Drive…), copiez `config/local.example.toml` en `config/local.toml` et indiquez le dossier.

Les données réelles restent **sur l'ordinateur** : `data/` (feuilles brutes, sel de pseudonymisation) et `output/` sont exclus de git. Avant chaque commit ou publication, la commande suivante vérifie qu'aucun nom de vrai joueur n'apparaît dans les fichiers versionnés ni dans la démo :

```bash
uv run python scripts/verifier-confidentialite.py
```

## Comment c'est fait

```text
epreuves.fff.fr ──(Playwright, Chrome visible)──> data/raw/*.json  (minimisé : seule la composition du club est gardée)
      └─> pipeline.py : tables de travail -> calcul des minutes (minutes.py) -> tables finales SQLite
      └─> checks.py   : 15 contrôles SQL (unicité, exactitude, complétude, fraîcheur, cohérence)
      └─> rules.py    : alertes (brûlés, dernier match, cartons, charge)
      └─> dashboard.py + templates/dashboard.html.j2 -> un fichier HTML autonome
```

- **Minutes jouées** : chaque titulaire entre à la minute 0. Un remplacement fait sortir un joueur et en fait entrer un autre ; un carton rouge sort le joueur définitivement ; un carton blanc l'exclut 10 minutes. Un match dure 90 minutes, plus 30 en cas de prolongation. Le temps additionnel n'est pas compté : la FFF ne le publie pas de façon fiable. Les cas impossibles (sortie d'un joueur absent…) sont journalisés et contrôlés (K1).
- **Contrôles** : une requête SQL par contrôle, qui renvoie les lignes en défaut (zéro ligne = succès). Chaque défaut a une décision documentée : corrigé, exclu ou signalé. Le résultat est visible dans le terminal, dans `rapport-qualite.md` et dans l'onglet *Qualité* du tableau de bord.
- **Réglages** : tout ce qui est propre au club, à la saison ou au règlement se trouve dans `config/club.toml` (équipes, seuils, couleurs), pas dans le code.

## Documentation

| Document | Contenu |
|---|---|
| [Fiche produit](docs/fiche-produit.md) | utilisateur, décision, promesse, sources, données personnelles (RGPD), risques |
| [Dictionnaire de données](docs/dictionnaire-donnees.md) | chaque table et chaque colonne |
| [Journal de méthode](docs/journal-methode.md) | décisions datées, usage de l'IA, ce que je referais |
| [Règles métier](docs/regles-metier.md) | calcul des minutes, règles des brûlés, des cartons et de la charge |
| [CHANGELOG](CHANGELOG.md) | versions |
| [AGENTS.md](AGENTS.md) | consignes pour les assistants de code |

## Limites et avertissements

- Les seuils réglementaires (joueurs brûlés, suspensions) sont **indicatifs**. Ils reprennent les principes des règlements FFF et doivent être validés avec les règlements 2026-2027 de la Ligue régionale et du District. **La feuille officielle et la commission de discipline font foi.**
- Les conditions d'utilisation du site de la FFF n'autorisent pas la réutilisation de ses contenus sans accord. La collecte automatique est faite ici dans un cadre pédagogique et interne au club : un seul navigateur, une page toutes les 2,5 secondes, les seules équipes du club, aucune republication des données réelles. Le détail figure dans la [fiche produit](docs/fiche-produit.md#sources).
- Pas de postes : la feuille de match ne donne que les numéros, et un numéro ne dit pas où joue un joueur.

## Licence

Code sous licence MIT (voir `LICENSE`). Les données de la FFF ne sont pas incluses dans ce dépôt.
