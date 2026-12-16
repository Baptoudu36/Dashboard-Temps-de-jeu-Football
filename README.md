# Temps de jeu · club de football amateur

[![CI](https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football/actions/workflows/ci.yml/badge.svg)](https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football/actions/workflows/ci.yml) [![Démo en ligne](https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football/actions/workflows/pages.yml/badge.svg)](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/)

Tableaux de bord du **temps de jeu de quatre groupes seniors masculins d'un club de football** : Groupe R2, Groupe R3, Groupe D1 et Groupe D3. Ils sont construits automatiquement à partir des feuilles de match publiées par la FFF.

**Dépôt anonymisé.** Le produit sert un vrai club amateur, mais aucun club réel n'est nommé ici. La démo met en scène un club fictif, le **« FC STAPS »**, avec des joueurs, des adversaires et des résultats inventés. L'identité du vrai club (nom, numéros FFF, écusson) reste sur mon Mac personnel, dans `config/local.toml`, qui n'est jamais versionné.

Projet individuel de Baptiste Augros pour le cours *Démarche qualité* (M2, Simon Bastide), en suivant le [guide du cours](https://simide.github.io/quality-approach-guide/fr/).

| | |
|---|---|
| **Pour qui** | Les coachs de groupes seniors, membres du staff, responsable sportif & joueurs ; les joueurs ont à leurs dispositions une version qui leur est propre |
| **Décision aidée** | Composer les équipes du week-end : qui peut jouer où, qui manque de temps de jeu, qui est suspendu ou risque de l'être |
| **Fraîcheur** | Mise à jour automatique chaque lundi à 8 h 30, ou à la demande |
| **Version livrée** | 1.2.0, étiquette git `v1.2.0` ([release](https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football/releases/tag/v1.2.0), [CHANGELOG](CHANGELOG.md)) |
| **Limites** | Minutes sans temps additionnel, règles de participation et de suspension indicatives et à vérifier selon entités de rattachement (District / Ligues / Fédération), collecte dépendante du site de la FFF : voir [Limites](#limites-et-avertissements) |

## Où trouver chaque attendu du cours

| Attendu (guide du cours) | Où le trouver |
|---|---|
| Un utilisateur et une promesse (cadrage) | [fiche produit](docs/fiche-produit.md) : utilisateur, décision, promesse, ce qui n'est pas garanti |
| Un produit utilisable | les deux tableaux de bord HTML ([démo en ligne](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/)), `joueurs.csv`, la base SQLite |
| Qualité des données | 15 contrôles en SQL ([`checks.py`](src/tempsdejeu/checks.py)) sur les 5 dimensions, chacun avec sa décision (corrigé, exclu, signalé) ; résultat dans le terminal, `rapport-qualite.md` et la page *Données* ; défauts réels examinés dans le [journal](docs/journal-methode.md#données-réelles--premier-passage-13122026) ; origine dans le tableau des [sources](docs/fiche-produit.md#sources) ; colonnes dans le [dictionnaire](docs/dictionnaire-donnees.md) |
| Qualité du travail | relance en une commande (ci-dessous), dépendances figées (`uv.lock`), graine fixe, 61 tests, [CI](.github/workflows/ci.yml) sur Linux, Windows et macOS, version étiquetée `v1.2.0` |
| Recul sur la méthode | [journal de méthode](docs/journal-methode.md) : décisions datées, usage de l'IA (gardé, rejeté, corrigé), échecs analysés, ce que je referais |
| Ni donnée personnelle ni secret | données réelles hors du dépôt (`.gitignore`), club anonymisé, vérification de tout l'historique par [`verifier-confidentialite.py`](scripts/verifier-confidentialite.py) ; six questions RGPD dans la [fiche produit](docs/fiche-produit.md#données-personnelles-rgpd) |

## Les deux tableaux de bord

- **Version coachs** : une page Club, une page par groupe et une page Données. Chaque page de groupe donne le bilan, les situations à regarder avant le prochain match, quelques constats calculés et l'effectif avec la part du temps de jeu de chaque joueur et ses 5 derniers matchs. Les situations signalées sont :
  - joueurs suspendus (3 avertissements en 10 matchs officiels, ou carton rouge) ou à 1 carton de la suspension ;
  - joueurs qui ne peuvent pas descendre au prochain match (règle du dernier match) ;
  - joueurs bloqués ou bientôt bloqués dans un groupe inférieur (principe de l'art. 167 des Règlements généraux FFF) ;
  - peu de temps de jeu, beaucoup de matchs.
- **Version joueurs** : « Mes stats » (chacun choisit son nom : matchs, titularisations, minutes, buts, cartons, parcours par groupe), les résultats et buteurs de chaque groupe, les chiffres du club. Sans les alertes réservées aux coachs ni la page Données.

Chaque tableau de bord est **un seul fichier HTML** autonome (données, style, logo compris) : il s'ouvre dans un navigateur, sans serveur ni connexion.

## Où trouver les tableaux de bord : vraies données et démo

Le même programme produit deux jeux de tableaux de bord :

| | Données | Où les voir |
|---|---|---|
| **Vrais tableaux de bord** | le vrai club et ses vrais joueurs (« Prénom N. »), saison 2026-2027 | sur l'ordinateur du club : `output/dashboard-coachs.html` et `output/dashboard-joueurs.html`, après `uv run tempsdejeu update`, puis copiés dans le dossier partagé avec les coachs. **Jamais dans ce dépôt.** |
| **Démo** | le club fictif « FC STAPS » sur une saison **inventée** (joueurs, adversaires, résultats), même code, mêmes pages | en ligne : [version coachs](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/) · [version joueurs](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/joueurs.html) · [rapport qualité](https://baptoudu36.github.io/Dashboard-Temps-de-Jeu-Football/rapport-qualite.md) ; ou en local dans `output/demo/` après `uv run tempsdejeu demo` |

**Pourquoi les vrais tableaux ne sont pas ici.** Les noms des joueurs, même réduits à « Prénom N. », sont des données personnelles, et nommer le club suffirait à les retrouver sur le site public de la FFF. Le cours interdit toute donnée personnelle dans un dépôt public et dans son historique, et le RGPD impose de limiter leur diffusion aux personnes concernées (les coachs et les joueurs du club). Le dossier `output/` est donc exclu de git. Les vrais tableaux de bord peuvent être présentés à la demande en direct lors de la restitution du projet et transmis à l'enseignant en pièce jointe, en dehors du dépôt.

![Version coachs : page du Groupe D1 (démo, données fictives)](docs/apercu.png)

![Version joueurs : « Mes stats » (démo, données fictives)](docs/apercu-joueurs.png)

## Relancer le projet (démo, environ 2 minutes)

Prérequis : [git](https://git-scm.com/downloads) et [uv](https://docs.astral.sh/uv/getting-started/installation/), qui installe lui-même Python 3.12. Ni Chrome ni connexion au site de la FFF ne sont nécessaires.

```bash
git clone https://github.com/Baptoudu36/Dashboard-Temps-de-Jeu-Football.git
cd Dashboard-Temps-de-Jeu-Football
uv sync --locked
uv run tempsdejeu demo
```

Résultat attendu :

- le terminal affiche le rapport des 15 contrôles qualité. Il annonce « 1 contrôle réussi sur 15 », et c'est voulu : la démo injecte un défaut pour chacun des 14 autres contrôles, et chacun trouve exactement le sien. Seul F1 (fraîcheur) n'a pas de défaut injecté ;
- le dossier `output/demo/` contient `index.html` (version coachs), `joueurs.html` (version joueurs), `rapport-qualite.md`, `joueurs.csv` (ouvrable dans Excel) et `demo.sqlite`. Ouvrez les deux fichiers HTML dans un navigateur.

La saison fictive est générée avec une graine fixe : deux exécutions donnent exactement les mêmes fichiers. Chaque groupe a sa poule de 12 équipes imaginaires et un calendrier aller-retour de 22 journées.

Pour retrouver exactement la version livrée, faites `git switch --detach v1.2.0` avant `uv sync --locked`.

| Commande | Effet |
|---|---|
| `uv run tempsdejeu demo` | saison fictive avec un défaut injecté par contrôle → `output/demo/` |
| `uv run tempsdejeu demo --sans-defauts --strict` | saison fictive propre ; code de sortie 1 si un contrôle échoue |
| `uv run pytest` | 61 tests (calcul des minutes, contrôles, règles, collecte, chaîne complète, versions coachs et joueurs, séparation démo / vrai club) |
| `uv run ruff check . && uv run ruff format --check .` | style du code |

> **Chemin contenant « : »**. uv refuse un dossier de projet dont le chemin contient deux-points (par exemple `Master 2 - 2026 : 2027`). Dans ce cas, placez l'environnement ailleurs avant toute commande :
> `export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/temps-de-jeu"`

## Utilisation réelle (ordinateur du club)

Une fois, avant la première collecte : copiez `config/local.example.toml` en `config/local.toml` et remplissez l'identité du vrai club (nom, numéros FFF, identifiant de chaque équipe, écusson rangé dans `data/`). Le fichier explique où lire ces numéros. Sans lui, les commandes réelles s'arrêtent avec un message clair ; la démo, elle, ne le lit jamais.

```bash
uv run tempsdejeu update            # collecte FFF + construction → output/dashboard-coachs.html et output/dashboard-joueurs.html
uv run tempsdejeu update --refresh  # relit toutes les feuilles de match, pas seulement les récentes
uv run tempsdejeu build             # reconstruit sans recollecter (à partir de data/raw)
```

`update` ouvre une fenêtre **Google Chrome** visible : le site de la FFF refuse les navigateurs sans fenêtre. Le programme parcourt le calendrier de chaque équipe mois par mois et lit les feuilles de match. Il faut compter 3 à 5 minutes la première fois, puis moins d'une minute, car seules les feuilles récentes sont relues. Si Chrome n'est pas installé, mettez `navigateur = "chromium"` dans `config/club.toml` et lancez `uv run playwright install chromium`.

**Mise à jour automatique chaque lundi** (macOS) :

```bash
./scripts/planifier-lundi.sh install   # aussi : status, now, uninstall
```

Une notification macOS indique le résultat de chaque mise à jour. Pour copier automatiquement les deux tableaux de bord dans un dossier partagé (iCloud Drive, Google Drive…), indiquez le dossier dans `config/local.toml` : ils y sont déposés sous les noms `temps-de-jeu-coachs.html` et `temps-de-jeu-joueurs.html`. Partagez le premier avec les coachs seulement.

Avant chaque commit ou publication, cette commande vérifie qu'aucun vrai joueur **ni le vrai club** (nom, numéros FFF, identifiants d'équipes, mots interdits de `config/local.toml`) n'apparaît dans les fichiers versionnés, dans la démo, ni dans aucun commit passé ou message de commit :

```bash
uv run python scripts/verifier-confidentialite.py --historique
```

## Architecture

```text
.
├── src/tempsdejeu/               le programme (commande `tempsdejeu`)
│   ├── cli.py                    commandes demo, update, collect, build
│   ├── collect.py                collecte des calendriers et feuilles de match (Playwright), minimisation à la source
│   ├── minutes.py                calcul des minutes jouées à partir des événements d'un match
│   ├── pipeline.py               JSON bruts → base SQLite (tables de travail, puis tables finales), pseudonymes
│   ├── checks.py                 15 contrôles qualité en SQL et rapport Markdown
│   ├── rules.py                  situations signalées aux coachs (suspensions, dernier match, groupes bloqués, charge)
│   ├── dashboard.py              données des pages, version joueurs filtrée, logo intégré, export CSV
│   ├── synthetic.py              saison fictive de la démo, avec un défaut injecté par contrôle
│   └── templates/                pages HTML : coachs.html.j2, joueurs.html.j2, socle commun _core.js et _style.css
├── config/
│   ├── club.toml                 groupes (nom, niveau, couleur), seuils des règles, club fictif de la démo
│   └── local.example.toml        modèle de config/local.toml : identité du vrai club, dossier partagé
├── assets/logo-club.png          écusson dessiné du club fictif « FC STAPS »
├── tests/                        61 tests pytest
├── scripts/
│   ├── planifier-lundi.sh        mise à jour automatique du lundi (launchd, macOS)
│   └── verifier-confidentialite.py   ni vrai joueur ni vrai club dans le dépôt, la démo ou l'historique
├── docs/                         fiche produit, dictionnaire de données, règles métier, journal de méthode, notes de version, aperçus
├── .github/workflows/            ci.yml (tests et contrôles sur Linux, Windows, macOS) ; pages.yml (démo en ligne)
├── pyproject.toml, uv.lock       dépendances, versions exactes figées
│
├── config/local.toml (non versionné)  identité du vrai club
├── data/      (non versionné)    feuilles de match brutes réelles, sel de pseudonymisation, écusson réel
└── output/    (non versionné)    vrais tableaux de bord, base réelle, rapport ; output/demo/ pour la démo
```

Chaîne de traitement, identique pour les vraies données et pour la démo :

```text
epreuves.fff.fr ──(Chrome visible)──> data/raw/*.json        (démo : synthetic.py ──> output/demo/raw/)
      └─> pipeline.py + minutes.py ──> base SQLite
      └─> checks.py  ──> rapport-qualite.md + page Données
      └─> rules.py   ──> situations à regarder
      └─> dashboard.py + templates/ ──> tableau de bord coachs + tableau de bord joueurs (HTML autonomes) + joueurs.csv
```

- **Minutes jouées** : chaque titulaire entre à la minute 0. Un remplacement fait sortir un joueur et en fait entrer un autre ; un carton rouge sort le joueur définitivement ; un carton blanc l'exclut 10 minutes. Un match dure 90 minutes, plus 30 en cas de prolongation. Le temps additionnel n'est pas compté : la FFF ne le publie pas. Les cas impossibles (sortie d'un joueur absent…) sont journalisés et contrôlés (K1).
- **Contrôles** : une requête SQL par contrôle, qui renvoie les lignes en défaut (zéro ligne = succès), sur les 5 dimensions du cours (unicité, exactitude, complétude, fraîcheur, cohérence). Chaque défaut a une décision documentée : corrigé, exclu ou signalé. Le résultat est visible dans le terminal, dans `rapport-qualite.md` et dans la page *Données* de la version coachs, en langage courant.
- **Statistiques** : calculées sur les matchs officiels (championnat et coupes). Les amicaux figurent dans les résultats, mais la FFF ne publie pas leurs feuilles : ils ne comptent pas dans le temps de jeu.
- **Réglages** : tout ce qui est propre à la saison ou au règlement se trouve dans `config/club.toml`, et l'identité du vrai club dans `config/local.toml`, jamais dans le code.

## Documentation

| Document | Contenu |
|---|---|
| [Fiche produit](docs/fiche-produit.md) | utilisateur, décision, promesse, sources, données personnelles (RGPD), risques |
| [Dictionnaire de données](docs/dictionnaire-donnees.md) | chaque table et chaque colonne |
| [Règles métier](docs/regles-metier.md) | calcul des minutes, groupes bloqués, dernier match, suspensions, charge |
| [Journal de méthode](docs/journal-methode.md) | décisions datées, usage de l'IA, ce que je referais |
| [CHANGELOG](CHANGELOG.md) | versions |
| [AGENTS.md](AGENTS.md) | consignes pour les assistants de code |

## Limites et avertissements

- Les seuils réglementaires (groupes bloqués, suspensions) sont **indicatifs**. Ils reprennent les principes des règlements FFF et doivent être validés avec les règlements 2026-2027 de la Ligue régionale et du District. **La feuille officielle et la commission de discipline font foi.**
- Les conditions d'utilisation du site de la FFF n'autorisent pas la réutilisation de ses contenus sans accord. La collecte automatique est faite ici dans un cadre pédagogique et interne au club : un seul navigateur, une page toutes les 2,5 secondes, les seules équipes du club, aucune republication des données réelles. Le détail figure dans la [fiche produit](docs/fiche-produit.md#sources).
- Pas de postes : la feuille de match ne donne que les numéros, et un numéro ne dit pas où joue un joueur.

## Licence

Code sous licence MIT (voir `LICENSE`). Les données de la FFF ne sont pas incluses dans ce dépôt.
