# Plateforme Big Data pour l'analyse des communications IoT (IoT-23)

Projet Big Data Analytics, Master 2 Génie Logiciel, Université de Boumerdès.

Infrastructure de données reproductible pour étudier les communications réseau IoT, en vue de la détection d'intrusions.

## Pipeline

Fichiers bruts Zeek (conn.log.labeled) -> validation et nettoyage -> MongoDB (flux) -> Neo4j (graphes de communication) -> Redis (compteurs, fenêtres temporelles, Streams) -> tableau de bord et classifieurs (Random Forest / XGBoost)

## Données

Jeu de données IoT-23 (Stratosphere Laboratory), 23 captures (20 malveillantes, 3 bénignes).
Page officielle : https://www.stratosphereips.org/datasets-iot23

Seuls les fichiers bruts officiels sont utilisés (bro/conn.log.labeled). Les CSV Kaggle et toute copie prétraitée sont interdits. Les données ne sont pas versionnées dans Git.

### Télécharger les données (environ 8,7 Go)

Archive légère : https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/iot_23_datasets_small.tar.gz

    mkdir data\raw
    curl.exe -L -o data\raw\iot_23_datasets_small.tar.gz https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/iot_23_datasets_small.tar.gz
    tar -xzf data\raw\iot_23_datasets_small.tar.gz -C data\raw

Prévoir environ 9 Go pour l'archive et de la place supplémentaire pour l'extraction (vérifiez l'espace disque avant).

## Structure du dépôt

| Dossier | Contenu |
|---|---|
| src/iot23/ingestion/ | Parsing, nettoyage, ingestion MongoDB |
| src/iot23/graph/ | Graphe Neo4j |
| src/iot23/streaming/ | Compteurs et Streams Redis |
| src/iot23/features/ | Export des features |
| src/iot23/models/ | Classifieurs |
| src/iot23/dashboard/ | Tableau de bord |
| benchmarks/ | Benchmarks (avec/sans index) |
| docs/ | Schéma, documentation, handoff |
| rapport/ | Rapport LaTeX |
| data/ | Données locales (ignorées par Git) |

## Démarrage rapide

    docker compose up -d
    python src\iot23\ingestion\run_all.py

Services : MongoDB localhost:27017, Neo4j localhost:7474, Redis localhost:6379.

## Documentation

- docs/HANDOFF_A.md : schéma MongoDB, chaîne de connexion, exemples de requêtes
- rapport/ : rapport final

## Équipe

Équipe de 3 étudiants, encadrée par C. Salmi.
## Chaîne complète (de bout en bout)

Toutes les commandes se lancent depuis la racine du dépôt (PowerShell). Prérequis : Docker Desktop, Python 3.11, `pip install -r requirements.txt`.

### 1. Démarrer les bases

    docker compose up -d

MongoDB : `localhost:27017`, Neo4j : `localhost:7474` (utilisateur `neo4j`, mot de passe défini dans `docker-compose.yml`), Redis : `localhost:6379`.

### 2. Nettoyage et ingestion MongoDB (Partie A)

    python src\iot23\ingestion\run_all.py data\raw
    python src\iot23\ingestion\run_all.py data\raw --max-mb 3000   # option : ignorer les très gros fichiers
    python src\iot23\ingestion\run_all.py data\raw --force         # option : refaire le nettoyage

Pour une seule capture :

    python src\iot23\ingestion\parse_iot23.py data\raw\<capture>\bro\conn.log.labeled
    python src\iot23\ingestion\ingest_mongo.py

Résultats : `clean\<capture>.csv`, `clean\<capture>.quality.json` (lignes lues, gardées, rejetées, doublons, labels, SHA-256), `results\ingest_times.csv` et `results\quality_summary.csv`.

### 3. Graphe Neo4j (Partie B)

    python scripts\transfer_capture.py <capture>   # une capture
    python scripts\transfer.py                     # toutes les captures

Les hôtes sont des nœuds `Host` (contrainte d'unicité sur `ip`) et les communications des relations `COMMUNICATES_WITH`.

### 4. Compteurs et Streams Redis (Partie B)

    python scripts\redis_counters_fast.py <capture>          # compteurs + Stream des 10 000 premiers flux
    python scripts\redis_counters_fast.py <capture> 50000    # taille du Stream au choix

### 5. Benchmarks

    python benchmarks\benchmark.py

### 6. Tests automatiques

    python -m pytest tests -v

Les 5 tests vérifient le SHA-256, la lecture de l'en-tête Zeek, les règles de nettoyage et les compteurs du rapport qualité.
