# Fiche de cadrage | SmartMaintain | 2026–2027

## 1. Informations générales et équipe

**Titre** : Détection des pannes industrielles et suivi des modèles. Binôme encadré par Haythem Ghazouani. Répartition proposée à confirmer : Ramzi Fridhi (données, DVC et orchestration) ; Nader Matteli (modélisation, MLflow et service). Tests et soutenance en commun. Adresses universitaires et numéro de groupe à renseigner par le binôme. Dépôt de départ : https://github.com/killoa/SmartMaintain. Nom de remise attendu : `mlops-project-2026-groupeX` (remplacer X).

## 2. Problématique métier et cas d’usage

Lors d’un relevé, le responsable maintenance doit décider quelle machine inspecter. Une alerte signale des conditions associées à une panne ; la décision d’intervention reste humaine. Objectifs : détecter au moins 80 % des pannes et alerter sur moins de 2 % des relevés sans panne. Le coût d’une panne manquée et celui d’une inspection devront être estimés sur site.

## 3. Formulation ML et dataset

Classification binaire de `Machine failure` (1 : panne présente, 0 : absence de panne). AI4I 2020, UCI, 10 000 observations synthétiques, 14 colonnes, licence CC BY 4.0. Source : https://archive.ics.uci.edu/dataset/601/ai4i. Entrées : températures air et procédé (K), vitesse (tr/min), couple (N·m), usure (min), catégorie produit L/M/H. Les identifiants et les indicateurs de mécanisme de panne sont exclus. Tranche d’usure dérivée pour le suivi catégoriel. Le guide cite AI4I mais exige aussi deux catégories : l’acceptation de cette variable dérivée reste à confirmer. Mesures : F1 et précision moyenne, avec rappel et taux de faux positifs comme critères métier. Aucun horizon avant panne mesurable.

## 4. Architecture MLOps

| Composant | Mise en œuvre pour le binôme |
|---|---|
| Données et environnement | Git, Poetry, DVC, remote portable ou DagsHub |
| Tracking et Registry | Deux runs MLflow, matrices de confusion, courbe précision-rappel, version et alias champion |
| Inférence et isolation | FastAPI, Pydantic, endpoints unitaire et batch, Docker multi-stage non-root et Compose |
| Intégration continue | Ruff, Pytest, couverture > 75 %, GitHub Actions et rapport CML avec courbes sur PR |
| Orchestration | Prefect 3, tâches avec retries, work pool process, CRON lundi 08 h, heure de Tunis |
| Mise en service | Reconstruction de l’image avec la version enregistrée ; déploiement local explicite |
| Observabilité | KS, PSI, χ², rapports Evidently et export OpenMetrics ; contrôle du rappel sur données étiquetées |

## 5. Scénario de dérive

Référence : partition d’entraînement. Un lot de test reçoit un décalage de +5 K sur les deux températures. Alerte globale si au moins 30 % des six entrées dérivent. Les rapports conservent la variable, le test et son résultat. Dans un second scénario, le risque change à usure modérée sans modification des entrées. L’arrivée des étiquettes permet d’observer la baisse du rappel. Une alerte appelle une vérification des capteurs et des étiquettes avant une nouvelle version.

## 6. Jalons et validation

S2 : validation du sujet, des catégories et du dépôt. S4 : données versionnées, deux expériences, tests. S5 : API, Docker et CI. S6 : work pool et dérive. Remise : rapport de six pages, PR vérifiée, tag v1.0-release, démo en présentiel. Avis de l’enseignant : en attente.
