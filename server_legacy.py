"""server.py

- Serves the `frontend/` directory at /static and serves index.html at /
- Provides API endpoints used by the frontend:
    GET  /api/simulation     -> returns one simulated detection (uses models + CSV)
    POST /api/countermeasure -> accepts simple action requests
- Optionally launches `main.py` as a background process so the CLI simulation runs too

Run: python server.py         (by default will spawn main.py and open the browser)
      python server.py --no-main   (do not spawn main.py)

Requires packages listed in requirements.txt (FastAPI, uvicorn, pandas, scikit-learn)
"""

import argparse
import atexit
import os
import subprocess
import sys
import threading
import time
import webbrowser
from typing import Any, Dict

import pandas as pd
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# Import project components
from models.prioritizer import PriorityScorer
from models.anomaly_detector import AnomalyDetector
from decision_engine import DecisionEngine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
CSV_PATH = os.path.join(BASE_DIR, "synthetic_defence_data.csv")
CLASSIFIER_PKL = os.path.join(BASE_DIR, "models", "classifier.pkl")

app = FastAPI(title="ADDSS Server")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static assets
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# Load global resources
print("[server] Loading data and models...")
try:
    DF = pd.read_csv(CSV_PATH)
    print(f"[server] Loaded {len(DF):,} rows from {os.path.basename(CSV_PATH)}")
except Exception as e:
    print(f"[server] Failed to load CSV: {e}")
    DF = pd.DataFrame()

clf = None
try:
    import pickle
    with open(CLASSIFIER_PKL, "rb") as f:
        clf = pickle.load(f)
    print("[server] Classifier loaded from models/classifier.pkl")
except FileNotFoundError:
    print("[server] models/classifier.pkl not found — continuing without classifier")
except Exception as e:
    print(f"[server] Error loading classifier: {e}")

anomaly_detector = AnomalyDetector()
try:
    if DF is not None and not DF.empty:
        anomaly_detector.train(DF)
        print("[server] Anomaly detector trained")
except Exception as e:
    print(f"[server] Error training anomaly detector: {e}")

scorer = PriorityScorer()
engine = DecisionEngine()

# -- Utilities

def _to_native(v: Any):
    """Convert numpy / pandas scalar types into native python types for JSON.
    """
    try:
        if pd.isna(v):
            return None
    except Exception:
        pass

    if hasattr(v, "item"):
        try:
            return v.item()
        except Exception:
            pass

    return v


def _serialize_detection(obj_row: Dict[str, Any]) -> Dict[str, Any]:
    # Ensure correct types
    obj = {k: _to_native(v) for k, v in obj_row.items()}

    # Classification
    predicted_class = "Unknown"
    confidence = 0.0
    if clf is not None:
        try:
            # Build feature df similar to `main.py` features
            features = ['rcs', 'velocity', 'altitude', 'distance', 'heading', 'visual_conf']
            features_df = pd.DataFrame([{c: obj.get(c, 0) for c in features}])
            pred = clf.predict(features_df)
            probs = clf.predict_proba(features_df)
            predicted_class = str(pred[0])
            confidence = float(max(probs[0]))
        except Exception as e:
            print(f"[server] Classifier prediction failed: {e}")
            predicted_class = "Unknown"
            confidence = 0.0

    # Anomaly detection
    try:
        is_anom, anom_reason = anomaly_detector.detect_anomaly(obj)
    except Exception as e:
        is_anom, anom_reason = False, f"anomaly detection error: {e}"

    # Scoring
    try:
        score, category, factors = scorer.calculate_score(obj, predicted_class, confidence)
        # Convert category (Enum) to its friendly string
        cat_str = category.value if hasattr(category, 'value') else str(category)
    except Exception as e:
        score, cat_str, factors = 0.0, "Low", [f"scoring error: {e}"]

    threat_info = {
        "predicted_class": predicted_class,
        "confidence": confidence,
        "priority_score": float(score),
        "priority_category": cat_str,
        "is_anomaly": bool(is_anom),
        "anomaly_reason": anom_reason,
        "factors": factors
    }

    decision = engine.process_decision(int(obj.get('id', -1)), threat_info)

    return {
        "object": obj,
        "classification": {"predicted_class": predicted_class, "confidence": confidence},
        "analysis": {
            "priority_score": float(score),
            "priority_category": cat_str,
            "factors": factors,
            "is_anomaly": bool(is_anom)
        },
        "decision": {"action": decision.get('action'), "rationale": decision.get('rationale'), "timestamp": decision.get('timestamp')}
    }


# --- Routes ---

@app.get("/")
async def index():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="index.html not found in frontend/")
    return FileResponse(index_path)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/api/simulation")
async def api_simulation():
    if DF is None or DF.empty:
        raise HTTPException(status_code=500, detail="No data available")

    row = DF.sample(n=1).iloc[0].to_dict()
    payload = _serialize_detection(row)
    return JSONResponse(payload)


@app.post("/api/countermeasure")
async def api_countermeasure(request: Request):
    payload = await request.json()
    # In a real system we'd enqueue and instrument an action; here we just acknowledge
    action = payload.get('action')
    target_id = payload.get('target_id')

    print(f"[server] Countermeasure request: action={action}, target_id={target_id}")
    return JSONResponse({"message": "Action queued"})


# --- Background process management (main.py) ---

_main_proc = None


def _start_main_process():
    global _main_proc
    main_py = os.path.join(BASE_DIR, "main.py")
    if not os.path.exists(main_py):
        print("[server] main.py not found; skipping launching the CLI simulation")
        return

    print("[server] Launching main.py as background process...")
    try:
        _main_proc = subprocess.Popen([sys.executable, main_py], cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        # Stream its stdout to server stdout in background thread
        def _stream_output(pipe):
            for line in iter(pipe.readline, ""):
                print(f"[main] {line.rstrip()}")
            pipe.close()

        t = threading.Thread(target=_stream_output, args=(_main_proc.stdout,), daemon=True)
        t.start()

    except Exception as e:
        print(f"[server] Failed to launch main.py: {e}")


def _stop_main_process():
    global _main_proc
    if _main_proc and _main_proc.poll() is None:
        print("[server] Terminating main.py process...")
        try:
            _main_proc.terminate()
            _main_proc.wait(timeout=3)
        except Exception:
            try:
                _main_proc.kill()
            except Exception:
                pass


atexit.register(_stop_main_process)


# --- Helper to run server and open browser ---

def run(host: str = "127.0.0.1", port: int = 8000, start_main: bool = True):
    if start_main:
        _start_main_process()

    # Open browser shortly after uvicorn starts
    def _open_browser_delayed():
        time.sleep(1.0)
        url = f"http://{host}:{port}/"
        try:
            print(f"[server] Opening browser at {url}")
            webbrowser.open(url)
        except Exception as e:
            print(f"[server] Could not open browser: {e}")

    # Fire browser opener as a thread
    threading.Thread(target=_open_browser_delayed, daemon=True).start()

    # Run uvicorn programmatically
    uvicorn.run("server:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run ADDSS server and optionally the CLI simulation")
    parser.add_argument("--no-main", action="store_true", help="Do not spawn main.py as a background process")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind the server")
    parser.add_argument("--port", default=8000, type=int, help="Port to listen on")
    args = parser.parse_args()

    try:
        run(host=args.host, port=args.port, start_main=(not args.no_main))
    except KeyboardInterrupt:
        print("[server] Interrupted, shutting down...")
        _stop_main_process()
        sys.exit(0)
