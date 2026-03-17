# Autonomous Defence Decision Support System (ADDSS)

A production-grade (FAANG-level) simulation system designed for automated threat detection, priority scoring, and countermeasure recommendation.

---

## 🚀 Overview

The ADDSS is a modular AI-powered system that monitors radar detections, classifies object types, detects anomalies (spoofing), and assists human operators in making engagement decisions. It features a tiered backend architecture, professional observability, and a reactive frontend.

## 📂 Folder Structure

```text
├── app/                        # Main application package
│   ├── api/                   # API Route definitions
│   │   └── defence.py         # Endpoints for simulation & countermeasures
│   ├── core/                  # Core system configuration & utilities
│   │   ├── config.py          # Centralized settings management
│   │   └── logging.py         # Structured JSON logging for observability
│   ├── schemas/               # Pydantic data models for validation
│   │   └── defence.py         # Request/Response schemas
│   ├── services/              # Business logic & Model orchestration
│   │   └── defence_service.py # Core logic for threat analysis
│   └── main.py                # FastAPI application entry point
├── frontend/                  # Tactical Dashboard (React/Canvas)
│   ├── app.jsx                # Radar visualization & logic
│   ├── index.html             # UI Entry point
│   └── style.css              # Cyber-themed styling
├── models/                    # ML & Logic Engines
│   ├── anomaly_detector.py    # Detection of spoofed/atypical signals
│   ├── prioritizer.py         # Priority scoring based on threat level
│   ├── classifier.py          # Training script for Random Forest
│   └── classifier.pkl         # Serialized ML model
├── tests/                     # Automated Test Suite
│   └── test_service.py        # Unit tests for the service layer
├── .github/workflows/         # CI/CD Infrastructure
│   └── ci.yml                 # Automated Linting & Testing pipe
├── Dockerfile                 # Multi-stage production container
├── docker-compose.yml         # Local development orchestration
├── pyproject.toml             # Project metadata & tool config (Ruff/Pytest)
├── ruff.toml                  # Linting & Formatting standards
├── requirements.txt           # Dependency management
└── synthetic_defence_data.csv  # Simulation data source
```

---

## 📄 File Understanding

### Backend Core (`app/`)
- **`main.py`**: Boots the FastAPI server, configures CORS, mounts the frontend, and initializes routes.
- **`services/defence_service.py`**: The "brain" of the app. It orchestrates ML inference, scoring, and decision engines.
- **`schemas/defence.py`**: Defines the "Contract" between backend and frontend, ensuring all data is strictly validated.
- **`core/logging.py`**: Implements FAANG-standard structured logging (JSON in production, human-readable in dev).

### Logic & ML (`models/`)
- **`prioritizer.py`**: Calculates a heuristic priority score using distance, velocity, and classification confidence.
- **`anomaly_detector.py`**: Uses Isolation Forest (or similar logic) to flag data that doesn't fit normal patterns (e.g., electronic spoofing).
- **`decision_engine.py`**: Translates technical scores into actionable recommendations (e.g., "ENGAGE" or "MONITOR").

### DevOps & Tooling
- **`Dockerfile`**: Minimalist image using multi-stage builds to keep production images lean (~100MB vs ~1GB).
- **`ruff.toml`**: Enforces strict code quality rules, ensuring the codebase remains maintainable and bug-free.

---

## 🛠️ Getting Started

### Prerequisites
- Python 3.10+
- Docker (Optional)

### Local Development
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the server:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Access at: `http://localhost:8000`

### Training Different Classifiers
Train and save a specific model:
```bash
python models/classifier.py --model random_forest
python models/classifier.py --model extra_trees
python models/classifier.py --model gradient_boosting
python models/classifier.py --model adaboost
python models/classifier.py --model xgboost
```

Saved models go to `models/<model>.pkl`.

To run the backend with a specific classifier:
```bash
set CLASSIFIER_NAME=xgboost
uvicorn app.main:app --reload
```

Or point directly to a file:
```bash
set CLASSIFIER_PKL=models\xgboost.pkl
uvicorn app.main:app --reload
```

To compare all supported models in one run:
```bash
python models/classifier.py --compare-all
```

To compare and save each trained model file:
```bash
python models/classifier.py --compare-all --save-models
```

### Running with Docker
```bash
docker-compose up --build
```

---

## 🧪 Testing & Quality
Run the test suite:
```bash
python -m pytest
```
Check code quality:
```bash
ruff check .
```
