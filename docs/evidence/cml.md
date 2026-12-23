## SmartMaintain

| Modèle | F1 | Rappel | Faux positifs |
|---|---:|---:|---:|
| logistic_regression | 0.242 | 0.824 | 339 |
| random_forest | 0.600 | 0.441 | 2 |

**logistic_regression** — courbe précision-rappel interpolée.

```mermaid
xychart-beta
    x-axis "Rappel (%)" [0,10,20,30,40,50,60,70,80,90,100]
    y-axis "Précision (%)" 0 --> 100
    line [100,88,49,47,40,37,34,26,16,9,4]
```

**random_forest** — courbe précision-rappel interpolée.

```mermaid
xychart-beta
    x-axis "Rappel (%)" [0,10,20,30,40,50,60,70,80,90,100]
    y-axis "Précision (%)" 0 --> 100
    line [100,100,97,97,97,90,86,74,52,30,3]
```