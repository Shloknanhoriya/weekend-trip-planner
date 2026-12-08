# WeekendEscapes — Multi-Agent AI Trip Planner

A full-stack, ML-enhanced weekend getaway planner that transforms travel preferences into ranked destinations, estimated budgets, route information, weather warnings and day-by-day itineraries.

**[Live Demo](https://weekendescapes-ai.vercel.app)** · **[Backend API](https://weekend-trip-planner-7zrj.onrender.com)** · **[API Documentation](https://weekend-trip-planner-7zrj.onrender.com/docs)**

![Python](https://img.shields.io/badge/Python-3.11-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688) ![React](https://img.shields.io/badge/React-19-61DAFB) ![ML](https://img.shields.io/badge/ML-150_features-orange) ![Tests](https://img.shields.io/badge/Unit_tests-6_passed-brightgreen)

## Overview

WeekendEscapes helps travellers discover weekend destinations based on their departure city, budget, dates, group size, interests and maximum travel duration. It combines a trained machine learning ranking model with deterministic planning components and external weather and routing services.

The application is a collaborative team project. Its agents are specialized software workflow components, not autonomous LLM agents.

## Key features

- Ten specialized agents coordinated by a central orchestrator.
- ML-enhanced destination ranking using 150 engineered features, with rule-based fallback.
- Expanded destination and origin-city catalogs.
- OSRM road routing, interactive route maps and estimated-route fallback.
- Open-Meteo weather forecasts and weather-aware warnings when forecast data is available.
- Estimated transport, accommodation, food and activity costs with budget comparison.
- Constrained itinerary planning and personalized recommendation explanations.
- Destination exploration, trip sharing and browser-local saved trips.
- Session-based signup, login and logout.
- Responsive Himalayan expedition-inspired interface.

## System architecture

```mermaid
flowchart TD
    UI[React and Vite frontend] --> API[FastAPI REST API]
    API --> O[Trip orchestrator]
    O --> R[Requirement and destination filtering]
    R --> ML[ML ranking and rule-based fallback]
    ML --> E[Weather, cost and transport enrichment]
    E --> P[Trip manager, activities and accommodation]
    P --> X[Explainability]
    X --> API
    ML --> M[Trained model and metadata]
    R --> D[Destination and origin catalogs]
    E --> W[Open-Meteo and OSRM]
    API --> A[Authentication service]
    A --> DB[SQLite session and account database]
```

The diagram groups agents by responsibility rather than specifying exact execution order.

### Agent responsibilities

| Agent | Responsibility |
| --- | --- |
| Requirement | Validate constraints and normalize the travel profile |
| Destination | Identify feasible destination candidates |
| Ranking | Rank candidates using ML or fallback scoring |
| Weather | Retrieve forecasts and generate warnings |
| Cost | Estimate expenses and compare against budget |
| Transport | Evaluate transport and route information |
| Trip Manager | Compose a practical day-by-day itinerary |
| Activity | Recommend relevant activities |
| Accommodation | Suggest estimated accommodation options |
| Explainability | Explain personalized destination recommendations |

## Machine learning

| Component | Implementation |
| --- | --- |
| Algorithm | Scikit-learn HistGradientBoostingRegressor |
| Task | Destination suitability score prediction and ranking |
| Input | 150 engineered features |
| Training data | Synthetic travel preference and destination examples |
| Model artifact | `backend/models/model.joblib` |
| Metadata | `backend/models/model_metadata.json` |
| Fallback | Rule-based ranking when ML inference is unavailable |

The feature pipeline represents travel constraints, destination characteristics, preferences and compatibility signals. The trained regressor predicts suitability scores used to order candidates. The resulting match score is a model-derived suitability indicator, not a calibrated probability of user satisfaction.

Training and feature generation are implemented in `backend/app/ml/`. The model is loaded for inference rather than retrained for every request. ### Training dataset and configuration

The dataset contains 27,318 synthetic user–destination samples generated from 1,187 profiles, using random seed 42.

| Split | Samples |
| --- | ---: |
| Training | 21,614 |
| Validation | 2,573 |
| Test | 3,131 |

Weak-label formula: `0.30 × interest + 0.25 × budget + 0.15 × group + 0.15 × season + 0.15 × travel + noise`.

The selected model uses learning rate 0.1, maximum 300 iterations, maximum depth 10, 31 leaf nodes, L2 regularization 1.0 and early stopping. The dataset incorporates corrected distance estimates for hill stations and blended highway/mountain travel speeds.

### Model evaluation

| Metric | Validation | Test |
| --- | ---: | ---: |
| MAE | 0.01852 | 0.01940 |
| RMSE | 0.02345 | 0.02563 |
| R² | 0.96371 | 0.95745 |
| NDCG@5 | 0.99448 | 0.99324 |
| NDCG@3 | 0.99327 | 0.99175 |
| Precision@3 | 0.48870 | 0.53889 |

### Model comparison (test split)

| Model | MAE ↓ | RMSE ↓ | R² ↑ | NDCG@5 ↑ | NDCG@3 ↑ | Precision@3 ↑ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Linear Regression | 0.04306 | 0.05455 | 0.80728 | 0.97949 | 0.97714 | 0.51389 |
| Random Forest | 0.02796 | 0.03836 | 0.90471 | 0.98516 | 0.98193 | 0.51111 |
| HistGradientBoosting | **0.01940** | **0.02563** | **0.95745** | **0.99324** | **0.99175** | **0.53889** |

### Permutation importance

| Feature | Mean importance |
| --- | ---: |
| `interact_cost_ratio` | 0.75478 |
| `interact_interest_cosine` | 0.75109 |
| `user_season_winter` | 0.10850 |
| `user_group_friends` | 0.08936 |
| `interact_travel_ratio` | 0.08029 |

These are recorded permutation importance scores, not percentage contributions. The separate `feature_importance` field in the metadata contains zero values and is not used for this interpretation.

**Evaluation limitation:** All reported metrics measure performance against synthetic weak labels, not real traveller feedback. NDCG@5 is a ranking metric, not classification accuracy. See [model metadata](backend/models/model_metadata.json) for the complete configuration and results.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19.2.8, Vite 8, JavaScript, CSS, Lucide React |
| Visualization | Three.js, Leaflet, React Leaflet |
| Backend | Python 3.11, FastAPI 0.141.1, Uvicorn, Pydantic, Requests |
| Machine learning | Scikit-learn 1.7.1, Joblib |
| External services | Open-Meteo, OSRM |
| Authentication | SQLite, hashed passwords, HttpOnly session cookies |
| Deployment | Vercel (frontend), Render (backend) |

## Repository structure

```text
weekend-trip-planner/
├── backend/
│   ├── app/
│   │   ├── agents/          # Agents, orchestrator, itinerary optimizer
│   │   ├── ml/              # Features, training, inference
│   │   ├── services/        # Weather, maps, authentication, transport
│   │   ├── schemas/         # Request and response validation
│   │   ├── models/          # Application data models
│   │   ├── utils/           # Cost, distance and weather utilities
│   │   └── main.py          # FastAPI application
│   ├── data/
│   │   ├── destinations_expanded.json
│   │   └── origin_cities.json
│   ├── models/
│   │   ├── model.joblib
│   │   └── model_metadata.json
│   └── requirements.txt
├── data/sample_destinations.json
├── frontend/
│   ├── src/components/      # Planner, results, maps and authentication UI
│   ├── src/lib/api.js       # API base URL
│   └── package.json
├── tests/                   # Budget, ranking and trip tests
└── README.md
```

## Local setup

Use Python 3.11, a current Node.js LTS release compatible with Vite 8, npm and Git.

```bash
git clone -b cv-demo https://github.com/Shloknanhoriya/weekend-trip-planner.git
cd weekend-trip-planner
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows PowerShell, activate the environment using `.\.venv\Scripts\Activate.ps1` instead.

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
```

Create `frontend/.env.local` with:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

Then run:

```bash
npm run dev
```

Open [localhost:5173](http://localhost:5173). Interactive API documentation is available at [localhost:8000/docs](http://localhost:8000/docs).

## Configuration

| Variable | Service | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Frontend | FastAPI base URL |
| `CORS_ALLOWED_ORIGINS` | Backend | Comma-separated allowed frontend origins |
| `AUTH_COOKIE_SECURE` | Backend | Enable secure cookies over HTTPS |
| `AUTH_DATABASE_PATH` | Backend | SQLite authentication database path |

Do not commit local environment files, credentials, authentication databases or generated caches.

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | API status message |
| GET | `/health` | Service and ML model health |
| GET | `/model/info` | Model information |
| POST | `/plan-trip` | Full trip planning pipeline |
| POST | `/plan-trip/simple` | Simplified planning pipeline |
| POST | `/plan-trip/legacy` | Legacy planning endpoint |
| POST | `/auth/signup` | Create account and session |
| POST | `/auth/login` | Authenticate and start session |
| GET | `/auth/me` | Retrieve current session user |
| POST | `/auth/logout` | Revoke session |

### Example trip request

```bash
curl --max-time 120 -X POST http://localhost:8000/plan-trip \
  -H 'Content-Type: application/json' \
  -d '{
    "location": "Delhi",
    "budget": 15000,
    "days": 2,
    "people": 2,
    "relationship": "couple",
    "interests": ["mountains", "trekking"],
    "max_travel_hours": 6,
    "start_date": "2026-12-11"
  }'
```

Replace `start_date` with a valid upcoming travel date. Budget is expressed in INR and the travel limit is in hours. Responses contain ranked recommendations and planning information; actual destinations, weather and costs depend on the request and available data.

### Health check

```json
{
  "status": "healthy",
  "ml_model": {
    "loaded": true,
    "type": "HistGradientBoosting",
    "features": 150
  }
}
```

A healthy model status confirms loading, not the completion of an end-to-end planning request.

## Authentication and persistence

The authentication service uses salted PBKDF2 password hashes and hashed session tokens. Sessions are delivered using HttpOnly cookies with a 30-minute expiry, as documented in the original implementation. The SQLite authentication database defaults to `backend/auth.db`.

An unauthenticated `/auth/me` request returns HTTP 401. This is expected for guest users and does not prevent guest trip planning. Cross-site cookie settings and browser restrictions can affect session restoration in production. Secure cookies alone do not resolve cross-site session issues. SQLite data on an ephemeral hosting filesystem may be lost on redeployment or restart. Saved trip plans currently use browser localStorage rather than account-level cloud synchronization.

## Testing

From the repository root with the Python environment activated:

```bash
PYTHONPATH=backend python -m unittest discover -s tests -v
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "backend"
python -m unittest discover -s tests -v
```

Latest local verification: **6 of 6 unit tests passed**. The ranking test exercised rule-based fallback due to a missing `starting_location` field; it does not independently validate ML inference.

Frontend production build:

```bash
cd frontend
npm ci
npm run build
```

The production build passed, with a non-blocking large-chunk warning for the TravelScene bundle.

## Deployment

The current deployment branch is `cv-demo`.

| Service | Configuration |
| --- | --- |
| Vercel | Root directory: `frontend`; build: `npm run build`; output: `dist` |
| Render | Root directory: `backend`; build: `pip install -r requirements.txt`; start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

Set the production frontend environment variable:

```dotenv
VITE_API_BASE_URL=https://weekend-trip-planner-7zrj.onrender.com
```

Set backend allowed origins and HTTPS cookie security:

```dotenv
CORS_ALLOWED_ORIGINS=https://weekendescapes-ai.vercel.app,http://localhost:5173,http://localhost:5174
AUTH_COOKIE_SECURE=true
```

Rebuild the frontend after changing Vite environment variables. Verify `/health`, CORS and a complete `/plan-trip` request after deployment.

## Limitations and roadmap

- Synthetic-data evaluation requires validation against real traveller preferences.
- Free-tier backend cold starts and external API delays can increase response time; intermittent planning delays have been observed.
- Routes and travel times are estimates, not live traffic guarantees.
- Hotel, transport and activity costs are estimates, not live booking quotes.
- Weather forecasts are limited by provider availability and forecast horizon.
- Future improvements: bounded request latency, stronger ML inference tests, durable account storage, reliable production sessions, cloud trip sync, live booking integrations, conversational planning and PDF itinerary export.

## Contributors

Developed collaboratively as a team project. See the repository's [contributor history](https://github.com/Shloknanhoriya/weekend-trip-planner/graphs/contributors) for individual contributions.

## License

No license is asserted here until a corresponding license file is confirmed in the repository.
