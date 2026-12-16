# Temps de jeu · FC STAPS

Tableaux de bord du **temps de jeu des quatre groupes seniors masculins du FC STAPS** : Groupe R2, Groupe R3, Groupe D1 et Groupe D3. Ils sont construits automatiquement à partir des feuilles de match publiées par la FFF.

Deux versions sont produites à chaque mise à jour :

- **coachs** : une page par groupe (bilan, effectif et part du temps de jeu de chaque joueur, ses 5 derniers matchs, rotation, matchs) et une page club. En tête, les situations à regarder avant le prochain match :
  - joueurs suspendus (3 avertissements en 10 matchs, ou carton rouge) ou à 1 carton de la suspension ;
  - joueurs qui ne peuvent pas descendre au prochain match (règle du dernier match) ;
  - joueurs bloqués ou bientôt bloqués dans un groupe inférieur (principe de l'art. 167 des Règlements généraux FFF) ;
  - peu de temps de jeu, beaucoup de matchs.
- **joueurs** : « Mes stats » (chacun choisit son nom : matchs, titularisations, minutes, buts, cartons, parcours par groupe), les résultats et buteurs de chaque groupe, les chiffres du club. Sans les alertes réservées aux coachs ni l'onglet sur la qualité des données.

Projet réalisé pour le cours *Démarche qualité* (M2, Simon Bastide), en suivant le [guide du cours](https://simide.github.io/quality-approach-guide/fr/).

| | |
|---|---|
| **Pour qui** | les coachs des 4 groupes seniors et le responsable sportif ; les joueurs (version joueurs) |
| **Décision aidée** | composer les équipes du week-end : qui peut jouer où, qui manque de temps de jeu, qui risque une suspension |
| **Fraîcheur** | mise à jour automatique chaque lundi à 8 h 30, ou à la demande |
| **Démo en ligne** | [version coachs](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/) · [version joueurs](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/joueurs.html) · [rapport qualité](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/rapport-qualite.md), à partir d'une saison **fictive** (voir plus bas) |

![Version coachs : page du Groupe D1 (données fictives)](docs/apercu.png)

![Version joueurs : « Mes stats » (données fictives)](docs/apercu-joueurs.png)

## Lancer la démonstration (aucune donnée personnelle)

Prérequis : [git](https://git-scm.com/downloads) et [uv](https://docs.astral.sh/uv/getting-started/installation/), qui installe lui-même Python 3.12.

```bash
git clone https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football.git
cd Dashboard-Temps-de-Jeu-Football
uv sync --locked
uv run tempsdejeu demo
```

Ouvrez ensuite `output/demo/index.html` (version coachs) et `output/demo/joueurs.html` (version joueurs) dans un navigateur.

La démonstration génère une saison **fictive mais réaliste** (graine fixe : le résultat est identique à chaque exécution), avec des joueurs et des adversaires inventés. Un défaut est injecté exprès pour chaque contrôle qualité : le rapport affiché dans le terminal montre que chaque contrôle le détecte.

| Commande | Effet |
|---|---|
| `uv run tempsdejeu demo` | saison fictive avec défauts injectés → `output/demo/` |
| `uv run tempsdejeu demo --sans-defauts --strict` | saison fictive propre ; code de sortie 1 si un contrôle échoue |
| `uv run pytest` | 54 tests (calcul des minutes, contrôles, règles, collecte, chaîne complète, versions coachs et joueurs) |
| `uv run ruff check . && uv run ruff format --check .` | style du code |

Les sorties : `index.html` et `joueurs.html` (tableaux de bord autonomes, un seul fichier chacun, logo compris), `rapport-qualite.md`, `joueurs.csv` (ouvrable dans Excel) et `demo.sqlite`.

> **Chemin contenant « : »**. uv refuse un dossier de projet dont le chemin contient deux-points (par exemple `Master 2 - 2026 : 2027`). Dans ce cas, placez l'environnement ailleurs avant toute commande :
> `export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/temps-de-jeu"`

## Utilisation réelle

```bash
uv run tempsdejeu update          # collecte FFF + construction → output/dashboard-coachs.html et dashboard-joueurs.html
uv run tempsdejeu update --refresh  # relit toutes les feuilles de match, pas seulement les récentes
uv run tempsdejeu build           # reconstruit sans recollecter (à partir de data/raw)
```

`update` ouvre une fenêtre **Google Chrome** visible : le site de la FFF refuse les navigateurs sans fenêtre. Le programme parcourt alors le calendrier de chaque équipe mois par mois et lit les feuilles de match. Il faut compter 3 à 5 minutes la première fois, puis moins d'une minute, car seules les feuilles récentes sont relues. Si Chrome n'est pas installé, mettez `navigateur = "chromium"` dans `config/club.toml` et lancez `uv run playwright install chromium`.

**Mise à jour automatique chaque lundi** (macOS) :

```bash
./scripts/planifier-lundi.sh install   # aussi : status, now, uninstall
```

Une notification macOS indique ensuite le résultat de chaque mise à jour. Pour copier automatiquement les deux tableaux de bord dans un dossier partagé (iCloud Drive, Google Drive…), copiez `config/local.example.toml` en `config/local.toml` et indiquez le dossier : ils y sont déposés sous les noms `temps-de-jeu-coachs.html` et `temps-de-jeu-joueurs.html`. Partagez le premier avec les coachs seulement.

Les données réelles restent **sur l'ordinateur** : `data/` (feuilles brutes, sel de pseudonymisation) et `output/` sont exclus de git. Avant chaque commit ou publication, la commande suivante vérifie qu'aucun nom de vrai joueur n'apparaît dans les fichiers versionnés ni dans la démo :

```bash
uv run python scripts/verifier-confidentialite.py --historique
```

L'option `--historique` parcourt aussi tous les commits passés : le dépôt doit être propre dans son historique, pas seulement dans sa dernière version.

## Comment c'est fait

```text
epreuves.fff.fr ──(Playwright, Chrome visible)──> data/raw/*.json  (minimisé : seule la composition du club est gardée)
      └─> pipeline.py : tables de travail -> calcul des minutes (minutes.py) -> tables finales SQLite
      └─> checks.py   : 15 contrôles SQL (unicité, exactitude, complétude, fraîcheur, cohérence)
      └─> rules.py    : alertes (groupes bloqués, dernier match, suspensions, charge)
      └─> dashboard.py + templates/ (coachs.html.j2, joueurs.html.j2, _core.js, _style.css) -> deux fichiers HTML autonomes
```

- **Minutes jouées** : chaque titulaire entre à la minute 0. Un remplacement fait sortir un joueur et en fait entrer un autre ; un carton rouge sort le joueur définitivement ; un carton blanc l'exclut 10 minutes. Un match dure 90 minutes, plus 30 en cas de prolongation. Le temps additionnel n'est pas compté : la FFF ne le publie pas de façon fiable. Les cas impossibles (sortie d'un joueur absent…) sont journalisés et contrôlés (K1).
- **Contrôles** : une requête SQL par contrôle, qui renvoie les lignes en défaut (zéro ligne = succès). Chaque défaut a une décision documentée : corrigé, exclu ou signalé. Le résultat est visible dans le terminal, dans `rapport-qualite.md` et dans l'onglet *Données* de la version coachs, rédigé en langage courant (ce qui manque, et ce que ça change pour les chiffres).
- **Statistiques** : calculées sur les matchs officiels (championnat et coupes). Les amicaux figurent dans les résultats mais la FFF ne publie pas leurs feuilles : c'est normal, ils ne comptent pas dans le temps de jeu.
- **Réglages** : tout ce qui est propre au club, à la saison ou au règlement se trouve dans `config/club.toml` (groupes, seuils, couleurs, logo), pas dans le code.
- **Logo** : écusson officiel du club, tel que publié sur la plateforme FFF « Épreuves » (`assets/logo-club.png`), intégré dans les pages : aucun appel réseau à l'ouverture.

## Documentation

| Document | Contenu |
|---|---|
| [Fiche produit](docs/fiche-produit.md) | utilisateur, décision, promesse, sources, données personnelles (RGPD), risques |
| [Dictionnaire de données](docs/dictionnaire-donnees.md) | chaque table et chaque colonne |
| [Journal de méthode](docs/journal-methode.md) | décisions datées, usage de l'IA, ce que je referais |
| [Règles métier](docs/regles-metier.md) | calcul des minutes, groupes bloqués, dernier match, suspensions, charge |
| [CHANGELOG](CHANGELOG.md) | versions |
| [AGENTS.md](AGENTS.md) | consignes pour les assistants de code |

## Limites et avertissements

- Les seuils réglementaires (groupes bloqués, suspensions) sont **indicatifs**. Ils reprennent les principes des règlements FFF et doivent être validés avec les règlements 2026-2027 de la Ligue régionale et du District. **La feuille officielle et la commission de discipline font foi.**
- Les conditions d'utilisation du site de la FFF n'autorisent pas la réutilisation de ses contenus sans accord. La collecte automatique est faite ici dans un cadre pédagogique et interne au club : un seul navigateur, une page toutes les 2,5 secondes, les seules équipes du club, aucune republication des données réelles. Le détail figure dans la [fiche produit](docs/fiche-produit.md#sources).
- Pas de postes : la feuille de match ne donne que les numéros, et un numéro ne dit pas où joue un joueur.

## Licence

Code sous licence MIT (voir `LICENSE`). Les données de la FFF ne sont pas incluses dans ce dépôt.
