# Small Business Survival Predictor

Full-stack ML app to predict startup survival probability with explainability and recommendations.

## Project Structure

```text
/project
  /data
  /ml_model
    /artifacts
  /backend
  /frontend
  train_model.py
  requirements.txt
```

## 1) Setup

```bash
cd project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Train ML Model

```bash
python train_model.py
```

Training data is loaded from `data/startup_data.csv` (prepared from the provided `startup_success_dataset.csv` source).

This writes:
- `ml_model/artifacts/model_bundle.joblib`
- `ml_model/artifacts/metrics.json`

## 3) Run Django Backend

```bash
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py runserver
```

API endpoints:
- `POST /api/predict/`
- `GET /api/health-score/`
- `POST /api/scenario/`
- `GET /api/industry-analysis/`
- `POST /api/benchmark/`
- `GET /api/recommendations/?user_id=...`
- `GET /api/history/?user_id=...`
- `POST /api/history/`
- `GET /api/insights/`

Example request:

```json
{
  "industry": "Retail",
  "employees": 10,
  "startup_age": 2,
  "funding": 200000,
  "revenue": 150000,
  "marketing_expense": 20000,
  "market_size": "medium",
  "customer_retention": 0.56,
  "founder_experience": 6
}
```

Scenario request example:

```json
{
  "base": {
    "user_id": "demo-user",
    "industry": "Retail",
    "employees": 10,
    "startup_age": 2,
    "funding": 200000,
    "revenue": 150000,
    "marketing_expense": 20000,
    "market_size": "medium",
    "customer_retention": 0.56,
    "founder_experience": 6
  },
  "scenarios": [
    { "label": "Funding to 500k", "overrides": { "funding": 500000 } },
    { "label": "Employees to 20", "overrides": { "employees": 20 } }
  ]
}
```

## 4) Run React Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend expects backend at `http://localhost:8000`.
