# Démo en 10 minutes sur le PC du binôme

## Préparation, avant de passer devant l’enseignant

Depuis **SmartMaintain** dans PowerShell, exécuter `powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1`. Garder Docker Desktop ouvert. Laisser ensuite ouverts les terminaux ci-dessous, tous placés dans ce même dossier.

**Terminal MLflow** — `.\.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000`. Ouvrir http://localhost:5000, expérience SmartMaintain-final, puis Models > SmartMaintain. Vérifier le numéro de version et le run associé.

**Terminal Prefect serveur** — `.\.venv\Scripts\prefect.exe server start`. Ouvrir http://localhost:4200.

**Terminal Prefect worker** — effectuer la création du pool une seule fois. La variable de chemin donne au worker l’emplacement de ce clone.
```powershell
$env:PREFECT_API_URL="http://127.0.0.1:4200/api"
$env:SMARTMAINTAIN_PROJECT_DIR=(Get-Location).Path
.\.venv\Scripts\prefect.exe work-pool create --type process smartmaintain-process
.\.venv\Scripts\prefect.exe deploy --all
.\.venv\Scripts\prefect.exe worker start --pool smartmaintain-process
```

**Terminal de commande** — lancer un premier flow avant la démo pour pouvoir en montrer un au statut Completed.
```powershell
$env:PREFECT_API_URL="http://127.0.0.1:4200/api"
.\.venv\Scripts\prefect.exe deployment run smartmaintain-training/hebdomadaire --watch
docker compose up --build -d --wait
```

## Séquence en séance

| Temps | Sur l’écran | Point à expliquer |
|---|---|---|
| 0–1 min | PR du groupe, déclencher Actions ou relancer un workflow | Le pipeline vérifie code, tests et conteneur. Garder le lien de la dernière exécution terminée. |
| 1–3 min | Docker Compose et Swagger, http://localhost:8000/docs | Envoyer un relevé, montrer le score et la version. Renvoyer une vitesse négative et observer le HTTP 422. |
| 3–5 min | MLflow, comparaison de deux runs et Registry | Le F1 de validation croisée détermine le champion. Identifier sur le registre le run renvoyé par /health. |
| 5–7 min | Prefect, déploiement hebdomadaire, worker et flow | Ouvrir le graphe d’une exécution, cliquer sur la tâche DVC. Montrer la planification lundi 08 h, Africa/Tunis. |
| 7–9 min | Exécuter le simulateur, ouvrir Evidently | Comparer normal et température. Deux températures sur six dérivent ; une alerte ne prouve pas la cause. |
| 9–10 min | Retour dans la PR et le rapport CML | Montrer la courbe, les fausses alertes, les pannes manquées et le statut réel du build. |

```powershell
$releve=@{type='M';air_k=298.1;process_k=308.6;rpm=1551;torque_nm=42.8;wear_min=0}
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/predict -Method Post -ContentType application/json -Body ($releve | ConvertTo-Json)
.\.venv\Scripts\python.exe -m smartmaintain.cli monitor --scenario temperature
Start-Process .\build\drift-temperature.html
.\.venv\Scripts\python.exe -m smartmaintain.cli monitor --scenario concept
Get-Content .\build\drift-concept.json
```

### Questions individuelles à répéter

- **Pourquoi exclure les cinq colonnes de panne ?** Elles décrivent le résultat à détecter ; leur présence en entrée fausserait l’évaluation.
- **Pourquoi DVC et MLflow ensemble ?** DVC retrouve la version des fichiers et des étapes. MLflow relie une expérience, ses scores et une version du modèle.
- **Pourquoi deux sortes de dérive ?** La chaleur change les entrées. Un nouveau mécanisme de panne change la relation entre mesures et résultat, parfois sans aucun changement statistique des entrées.
- **Doit-on déployer ce modèle ?** Son rappel est sous le minimum métier. L’alias champion désigne le meilleur candidat de la démo ; le feu vert industriel exige une validation terrain.
- **Qu’arrive-t-il pendant une panne du worker ?** Les runs planifiés attendent un worker disponible ; une tâche en échec peut être retentée selon son paramétrage.

### Publication et remise

1. Désigner le dépôt public `mlops-project-2026-groupeX` avec le véritable numéro et compléter les deux emails du synopsis. Demander la validation de la catégorie dérivée.
2. Si vous utilisez un nouveau dépôt vide, préserver l’historique avec le bundle fourni (voir le fichier LIRE-MOI à la racine du ZIP). Pousser une branche de travail, ouvrir une PR interne et examiner le commentaire CML ainsi que l’artefact de la CI. Chacun signe ses propres contributions.
3. Après CI verte et vérification du conteneur sur votre machine, fusionner, puis exécuter sur le commit validé `git tag v1.0-release` et `git push origin v1.0-release`. Mettre à jour la page 6 du rapport avec le lien de la PR si demandé. Soumettre l’URL réelle via le formulaire du cours.
