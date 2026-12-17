# SmartMaintain — Explainable AI for Predictive Maintenance

Predict machine failures **and explain why**, using the AI4I 2020 Predictive Maintenance dataset,
a Random Forest model and SHAP. The model is served by a FastAPI backend, stores its predictions
in PostgreSQL and is shown in a React dashboard that monitors a simulated fleet of 24 machines.

![Dashboard](docs/dashboard.png)

## Highlights

- **Machine learning:** 4 models compared on a strongly imbalanced dataset (3.4 % failures).
- **Explainability:** global and local SHAP explanations, compared with LIME.
- **The model rediscovers the physics:** SHAP shows the failure thresholds of the dataset
  (power below ~3 500 W or above ~9 000 W, temperature difference below 8.6 K at low speed)
  without the model ever being told these rules.
- **Full-stack app:** FastAPI + PostgreSQL + React, with live monitoring, history and a "what if" explainer.

## Results (test set, 1 995 machines, 66 failures)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Dummy (always "no failure") | 0.967 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic Regression | 0.849 | 0.169 | 0.909 | 0.284 | 0.950 |
| **Random Forest** | **0.992** | **0.892** | **0.879** | **0.885** | 0.985 |
| XGBoost | 0.989 | 0.824 | 0.848 | 0.836 | 0.987 |

- The Dummy model shows why **accuracy is misleading** here: 96.7 % while detecting no failure.
- 5-fold cross-validation: Random Forest F1 = 0.850 ± 0.015, XGBoost F1 = 0.835 ± 0.037.
  They are equivalent; Random Forest was kept because it is more stable.
- Confusion matrix (Random Forest): **58 failures detected, 8 missed, 7 false alarms**.
- SHAP shows that errors are not random: they sit **on the border of the physical rules**
  (e.g. temperature difference exactly at 8.6 K).

## Architecture

```
Simulator (24 machines) ──POST /readings──► FastAPI ──► Random Forest + SHAP
                                               │
                                               ▼
                                          PostgreSQL
                                               ▲
React dashboard ◄──── GET /stats, /trend, /machines, /shap/global ...
```

## Project structure

```
├── data/            AI4I 2020 dataset + train/test split
├── notebooks/       01 exploration · 02 preprocessing · 03 training · 04 explainability
├── src/             preprocessing.py · train.py · explain.py · predict.py
├── models/          trained model (best_model.joblib)
├── results/         comparison table, confusion matrix, SHAP and LIME plots
├── backend/         FastAPI API, database tables, fleet simulator
├── frontend/        React app (Vite)
└── dashboard/       first Streamlit prototype
```

## How to run (Windows / PowerShell)

**1. Python environment**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**2. Machine learning pipeline**
Download `ai4i2020.csv` from the [UCI repository](https://archive.ics.uci.edu/dataset/601) into `data/`, then:
```powershell
python src/preprocessing.py
python src/train.py
python src/explain.py
```

**3. Database**
Create a PostgreSQL database named `smartmaintain`, then a `.env` file at the project root
(never commit it):
```
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/smartmaintain
```
```powershell
python backend/init_db.py
```

**4. Run the app (3 terminals)**
```powershell
uvicorn main:app --app-dir backend --reload     # API      -> http://127.0.0.1:8000/docs
python backend/simulator.py                     # fleet simulator
cd frontend; npm install; npm run dev           # React    -> http://localhost:5173
```

## Limitations

- AI4I 2020 is a **synthetic** dataset: the failure rules are known, real data would be noisier.
- The fleet is **simulated**: readings are random samples of the test set, with no real time series.
- The output is a **risk score** (classes are re-balanced), not a calibrated probability.

## Tech stack

Python · pandas · scikit-learn · XGBoost · SHAP · LIME · FastAPI · SQLAlchemy · PostgreSQL · React · Recharts

## Author

**Tasnim Matoussi** — Master 2 RAIA (Advanced Robotics and AI), ISET Bizerte
GitHub: [tasnimematoussi-glitch](https://github.com/tasnimematoussi-glitch)