# SmartMaintain

Projet de Ramzi Fridhi et Nader Matteli · MLOps & Industrialisation de l’IA · Haythem Ghazouani

Le service classe un relevé de machine et renvoie une alerte de panne, un score et la version du modèle. Le jeu synthétique AI4I décrit l’état au moment du relevé. Le synopsis se trouve dans [SYNOPSIS.md](SYNOPSIS.md), le rapport dans [docs/Rapport_SmartMaintain.pdf](docs/Rapport_SmartMaintain.pdf) et le déroulé de soutenance dans [docs/DEMO.md](docs/DEMO.md).

## Démarrage sous Windows (PowerShell)

Prérequis : Python **3.12** accessible par `py -3.12`, Git et Docker Desktop en mode conteneurs Linux. Extraire entièrement le ZIP, conserver les deux dossiers côte à côte et ouvrir le sous-dossier **SmartMaintain**. Pour la première installation, prévoir Internet et plusieurs minutes.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
docker compose up --build -d --wait
Invoke-RestMethod http://localhost:8000/health
```

Le script prépare un environnement Poetry séparé des anciens essais et vérifie les erreurs à chaque étape. Les commandes utilisent le chemin explicite des exécutables. Sur une extraction neuve, le script restaure aussi l’historique Git depuis le bundle livré. Dans un ancien clone utilisant déjà un autre Python, préférer une nouvelle extraction. Si le port 8000 est occupé, libérer le port ou changer le premier port du mapping Compose.

### Démonstration rapide avec le modèle livré

Avec Docker Desktop déjà démarré, `docker compose up --build -d --wait` fonctionne directement depuis le dossier du projet extrait. La recette de build inclut le modèle fourni sous `build/champion.joblib`. Pour la démonstration du Registry sur **votre machine**, exécuter aussi le script de préparation. L’interface Swagger est sur http://localhost:8000/docs.

```powershell
$releve = @{type='M'; air_k=298.1; process_k=308.6; rpm=1551; torque_nm=42.8; wear_min=0}
Invoke-RestMethod http://localhost:8000/predict -Method Post -ContentType 'application/json' -Body ($releve | ConvertTo-Json)
```

### Depuis un clone Git ou sur Linux

Après installation de Poetry et de Python 3.12, lancer `poetry install`, puis `poetry run python -m smartmaintain.cli fetch`, `poetry run dvc repro` et `poetry run python -m smartmaintain.cli register`. Le téléchargement UCI vérifie l’empreinte du fichier contre le pointeur DVC. Le remote DagsHub `storage` provient du projet initial. Le remote `portable` du ZIP permet un `poetry run dvc pull -r portable` hors connexion après l’installation. Pour alimenter un nouveau remote local : `poetry run dvc push -r portable`.

## Architecture

```mermaid
flowchart TD
  A["AI4I et empreinte DVC"] --> B["Partitions 80/20"]
  B --> C["Validation croisée et apprentissage"]
  C --> D["MLflow Registry"]
  D --> E["Modèle versionné dans Docker"]
  E --> F["API FastAPI"]
  B --> G["Lots simulés"]
  E --> H["Suivi du rappel"]
  G --> H
  G --> I["KS, PSI, chi-deux et Evidently"]
  J["Prefect : work pool et CRON"] --> A
```

Les étapes DVC reconstruisent les jeux d’entraînement/test et les artefacts. L’enregistrement MLflow est séparé de leur cache : un nouvel ordinateur recrée son propre Registry. La sélection utilise le F1 moyen de cinq plis stratifiés sur l’entraînement. Le paquet de service porte le même identifiant de run que la version enregistrée. Un modèle déjà chargé reste dans le processus jusqu’au redéploiement.

## CI et vérifications

```powershell
.\.venv\Scripts\ruff.exe check src tests pipelines scripts
.\.venv\Scripts\pytest.exe --cov=smartmaintain --cov=pipelines --cov-report=term-missing --cov-fail-under=76
```

La CI reconstruit le pipeline, teste les schémas, la parité des prédictions, le Registry, la dérive et le conteneur. Sur les PR internes, CML publie les chiffres et les courbes précision-rappel en Mermaid. L’artefact Actions contient aussi le PNG. Utiliser une branche du même dépôt pour la démo. Le job commentaire nécessite les droits d’écriture sur les PR. Après publication, utiliser le badge réel généré par GitHub dans Actions > SmartMaintain CI ; le résultat local est consigné dans le rapport.

## Contenu et reproduction

- `src/smartmaintain` : données, apprentissage, API, monitoring et CLI.
- `pipelines/flow.py`, `prefect.yaml` : DAG, reprises et planification.
- `build/` : artefacts reconstruits. La distribution ZIP contient aussi les résultats exécutés et les rapports HTML. Les objets DVC sont fournis dans le dossier frère.
- `reports/`, `train.py`, `eda.py`, `threshold.py` : première version du projet, conservée pour comparaison. Les mesures finales sont celles de `build/metrics.json`.
- `docs/evidence/` : extraits de résultats de la version finale. Les notes de publication se trouvent dans `docs/DEMO.md`.

Source des données : [AI4I 2020 Predictive Maintenance Dataset, UCI](https://doi.org/10.24432/C5HS5C), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). La simulation de température et les étiquettes du scénario concept sont dérivées des partitions originales.
