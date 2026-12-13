# Plateforme Big Data pour l'analyse des communications IoT (IoT-23)

Projet « Big Data Analytics », Master 2 Génie Logiciel, Université de Boumerdès.
Enseignant : C. Salmi. Équipe : Rania GARITI, Siham SELLAMI, Ikram SAIDANI.

Ce dépôt contient une chaîne de traitement complète, reproductible en ligne de commande, pour étudier
les communications réseau d'objets connectés et préparer la détection d'intrusions :

```
fichiers Zeek bruts (conn.log.labeled)
  -> validation et nettoyage (rapport qualité par capture)
  -> MongoDB      : stockage des 325 millions de flux, index, requêtes
  -> Neo4j        : graphe des communications entre hôtes
  -> Redis        : compteurs par protocole, label, minute, hôte + rejeu des flux (Streams)
  -> features     : échantillon sans IP ni horodatage
  -> classifieurs : Random Forest et XGBoost (binaire et multi-classe)
  -> tableau de bord Streamlit et rapport de qualité / performance
```

Le rapport complet (méthode, justifications, résultats) est dans
[`rapport/rapport_complet_iot23.pdf`](rapport/rapport_complet_iot23.pdf).

## Données

- Jeu de données **IoT-23** du Stratosphere Laboratory : 23 captures (20 malveillantes, 3 bénignes),
  325 309 946 flux étiquetés. Page officielle : https://www.stratosphereips.org/datasets-iot23
- **Seuls les fichiers bruts officiels sont utilisés** : `bro/conn.log.labeled` de l'archive
  `iot_23_datasets_small.tar.gz` (environ 8,7 Go). Aucun CSV Kaggle, aucune copie prétraitée
  (Hugging Face ou autre).
- SHA-256 de l'archive utilisée :
  `44EE6B64CD311D116A06D0E22838BF39018BFC631B5D9CD7BA1B53DF5800E3E0`
- Les données ne sont pas versionnées (voir `.gitignore`). Le SHA-256 de chacun des
  23 fichiers est enregistré dans `clean/<capture>.quality.json`.

## Structure du dépôt

| Chemin | Contenu |
|---|---|
| `docker-compose.yml` | MongoDB 7, Neo4j 5 (avec Graph Data Science), Redis 7 |
| `requirements.txt` | dépendances Python |
| `src/iot23/ingestion/` | `parse_iot23.py` (nettoyage + rapport qualité), `ingest_mongo.py` (chargement MongoDB et index), `run_all.py` (toutes les captures) |
| `scripts/transfer_capture.py` | chargement d'une capture dans le graphe Neo4j |
| `scripts/redis_counters_fast.py` | compteurs Redis et Stream d'une capture |
| `scripts/proto_periode.py` | protocoles et période couverte par capture (`--all` pour les 23 captures) |
| `scripts/check_projet.py` | vérifie les fichiers du dépôt et l'état des trois bases |
| `scripts/diag_models.py` | détail des prédictions par capture (après l'entraînement) |
| `src/iot23/features/` | `export_features.py` : MongoDB -> `data/features.csv` |
| `src/iot23/models/` | `train.py` (binaire), `cv_by_capture.py` (validation croisée par capture), `train_multiclass.py` |
| `src/iot23/dashboard/` | `app.py` : tableau de bord Streamlit |
| `benchmarks/` | `benchmark.py` (requêtes avec / sans index), `bench_c.py` (requêtes sur une capture, débit d'insertion), `queries_demo.py` |
| `tests/` | `test_parse.py` : tests automatiques du nettoyage (pytest) |
| `clean/` | rapport qualité de chaque capture (`<capture>.quality.json`) |
| `results/` | temps d'ingestion, bilan qualité, benchmarks, métriques, matrices de confusion |
| `docs/mongodb.md` | base MongoDB : collections, structure d'un document, requêtes |
| `rapport/` | rapport final en PDF |
| `data/` | données locales, non versionnées |

## Prérequis

- Windows avec PowerShell, Docker Desktop, Python 3.11, Git
- Environ 9 Go pour l'archive, plus l'espace d'extraction et la base MongoDB
  (la base complète occupe 22,79 Go de données compressées et 37,57 Go d'index)

## Exécution pas à pas

Toutes les commandes se lancent depuis la racine du dépôt.

### 1. Démarrer les services et installer les dépendances

```powershell
docker compose up -d
pip install -r requirements.txt
```

MongoDB : `mongodb://localhost:27017` (base `iot23`). Neo4j : http://localhost:7474 et
`bolt://localhost:7687` (utilisateur `neo4j`, mot de passe dans `docker-compose.yml`).
Redis : `localhost:6379`.

### 2. Télécharger et vérifier les données brutes

```powershell
curl.exe -L -C - -o iot_23_datasets_small.tar.gz https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/iot_23_datasets_small.tar.gz
(Get-FileHash .\iot_23_datasets_small.tar.gz -Algorithm SHA256).Hash
mkdir data\raw
tar -xzf .\iot_23_datasets_small.tar.gz -C data\raw
```

### 3. Nettoyage et ingestion dans MongoDB

```powershell
# toutes les captures de moins de 3 Go, puis création des index secondaires
python src\iot23\ingestion\run_all.py data\raw --max-mb 3000
python src\iot23\ingestion\ingest_mongo.py --indexes-only

# grosses captures, une par une (exemple : 33-1)
$cid = "CTU-IoT-Malware-Capture-33-1"
$src = "data\raw\opt\Malware-Project\BigDataset\IoTScenarios\$cid\bro\conn.log.labeled"
python -W ignore src\iot23\ingestion\parse_iot23.py $src
python -W ignore src\iot23\ingestion\ingest_mongo.py "clean\$cid.csv"
```

Sorties : `clean\<capture>.csv` (non versionné), `clean\<capture>.quality.json`,
`results\ingest_times.csv`, `results\quality_summary.csv`, `results\run_log.txt`.

### 4. Tests et benchmarks MongoDB

```powershell
python -m pytest tests -v
python benchmarks\benchmark.py --runs 1
```

### 5. Graphe Neo4j et compteurs Redis (capture par capture)

```powershell
python scripts\transfer_capture.py CTU-IoT-Malware-Capture-3-1
python scripts\redis_counters_fast.py CTU-IoT-Malware-Capture-3-1
python scripts\proto_periode.py --all
```

### 6. Features, classifieurs, tableau de bord

```powershell
python src\iot23\features\export_features.py
python src\iot23\models\train.py
python src\iot23\models\cv_by_capture.py
python src\iot23\models\train_multiclass.py
python benchmarks\bench_c.py
streamlit run src\iot23\dashboard\app.py
```

### 7. Vérification globale

```powershell
python scripts\check_projet.py
```

## Principaux résultats

Tous les chiffres viennent des fichiers de `clean/` et `results/` et des mesures présentées dans le rapport.

| Domaine | Résultat |
|---|---|
| Qualité des données | 325 309 946 lignes lues = conservées = documents MongoDB ; 0 ligne mal formée, 0 rejetée, 0 doublon |
| Déséquilibre des classes | 90,51 % de flux malveillants ; 93,4 % des flux bénins sont dans 2 captures (43-1 et 35-1) |
| Protocoles et période | tcp 99,79 % ; flux du 2018-05-09 au 2019-09-21 |
| Valeurs manquantes | `duration` et octets : 72,42 % (connexions sans réponse) ; `service` : 99,99 % |
| Ingestion MongoDB | d'environ 16 800 flux/s (peu d'index) à 3 000 flux/s (8 index, base pleine), environ 26 h au total |
| Requêtes MongoDB | requête sélective : 0,0013 à 0,0023 s avec index contre 122 à 159 s sans index |
| Neo4j | 15 captures sur 23, 12 554 931 hôtes, 12 582 367 relations ; lecture indexée d'un hôte en 208 ms |
| Redis | 23 captures sur 23, 25,25 Mo en mémoire |
| Features | 339 713 flux échantillonnés sur les 23 captures, sans IP ni horodatage |
| Classification binaire (jeu de test fixe) | F1 0,396 (Random Forest) et 0,391 (XGBoost) |
| Classification binaire (validation croisée par capture) | F1 moyen 0,771, écart-type 0,159 |
| Classification multi-classe | exactitude 0,569 ; F1 macro 0,415 |

Benchmark des requêtes MongoDB sur la base complète (`results/query_benchmark.csv`) :

| Requête | Résultats | Avec index | Sans index |
|---|---:|---:|---:|
| Une IP source sur 1 heure | 7 284 | 0,0023 s | 159,4 s |
| Fenêtre de temps de 10 minutes | 1 313 | 0,0013 s | 122,4 s |
| tcp vers le port 23 | 54 048 629 | 10,5 s | 139,3 s |
| Tous les flux malveillants | 294 449 255 | 63,9 s | 173,4 s |

Choix pour éviter des résultats trompeurs :
- le jeu de test est formé de **captures entières** jamais vues à l'entraînement (pas de fuite entre
  les flux d'une même capture) ;
- les IP, horodatages, `uid` et `capture_id` ne sont **pas** utilisés comme features ;
- l'évaluation utilise la précision, le rappel, le F1 et la matrice de confusion, pas l'exactitude seule.

## Limites

- Neo4j ne contient que 15 captures sur 23 : les 8 plus grosses (surtout des scans) donneraient des
  centaines de millions de relations, au-delà de la mémoire et du disque disponibles.
- Les mesures ont été faites sur un seul poste (15,7 Go de mémoire), souvent en une seule exécution.

Le détail se trouve dans le rapport ([`rapport/rapport_complet_iot23.pdf`](rapport/rapport_complet_iot23.pdf)).
