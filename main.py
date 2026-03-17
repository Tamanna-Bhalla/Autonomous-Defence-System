import time
import pandas as pd
import pickle
import random
from models.prioritizer import PriorityScorer
from models.anomaly_detector import AnomalyDetector
from decision_engine import DecisionEngine

def load_models():
    print("Loading models...", flush=True)
    clf = None
    try:
        with open("models/classifier.pkl", "rb") as f:
            clf = pickle.load(f)
        print("Classifier loaded.", flush=True)
    except FileNotFoundError:
        print("Warning: models/classifier.pkl not found. Classification will be limited.", flush=True)
    except Exception as e:
        print(f"Error loading classifier: {e}", flush=True)
    
    detector = AnomalyDetector()
    try:
        print("Training anomaly detector...", flush=True)
        df = pd.read_csv("synthetic_defence_data.csv")
        detector.train(df)
        print("Anomaly detector trained.", flush=True)
    except Exception as e:
        print(f"Error training anomaly detector: {e}", flush=True)
    
    return clf, detector

def simulate_pipeline():
    # Load components
    clf, anomaly_detector = load_models()
    scorer = PriorityScorer()
    engine = DecisionEngine()
    
    # Load some data to stream
    try:
        df_full = pd.read_csv("synthetic_defence_data.csv")
        data_stream = df_full.sample(n=min(20, len(df_full))).to_dict('records')
    except Exception as e:
        print(f"Error loading data stream: {e}")
        return
    
    print("\nXXX AUTOMATED DEFENCE DECISION SUPPORT SYSTEM (ADDSS) - SIMULATION XXX\n")
    header = f"{'ID':<6} | {'TYPE (PRED)':<12} | {'CONF':<6} | {'DIST (m)':<10} | {'VEL (m/s)':<10} | {'PRIORITY':<10} | {'ACTION':<20}"
    print(header)
    print("-" * 100)
    
    for obj in data_stream:
        # 1. Feature Extraction (Simulated)
        features_df = pd.DataFrame([{
            'rcs': obj['rcs'],
            'velocity': obj['velocity'],
            'altitude': obj['altitude'],
            'distance': obj['distance'],
            'heading': obj['heading'],
            'visual_conf': obj['visual_conf']
        }])
        
        # 2. Threat Classification
        if clf:
            pred_class = clf.predict(features_df)[0]
            probs = clf.predict_proba(features_df)[0]
            confidence = max(probs)
        else:
            pred_class = "Unknown"
            confidence = 0.0
        
        # 3. Anomaly Detection
        is_anomaly, anomaly_reason = anomaly_detector.detect_anomaly(obj)
        
        # 4. Priority Scoring
        # We pass predicted class and confidence to the scorer
        score, category, factors = scorer.calculate_score(obj, pred_class, confidence)
        
        # 5. Explainability & Decision
        threat_info = {
            "predicted_class": pred_class,
            "confidence": confidence,
            "priority_score": score,
            "priority_category": category,
            "is_anomaly": is_anomaly,
            "anomaly_reason": anomaly_reason,
            "factors": factors
        }
        
        decision = engine.process_decision(obj['id'], threat_info)
        
        row_str = f"{obj['id']:<6} | {pred_class:<12} | {confidence:.2f}   | {obj['distance']:<10.0f} | {obj['velocity']:<10.0f} | {score:>5.1f} ({category.value[0]})  | {decision['action']:<20}"
        
        # Color coding (simulated by text)
        if decision['action'] == "ESCALATE TO COMMAND":
             print(f"\033[91m{row_str}\033[0m", flush=True) # Red
        elif "Alert" in decision['action'] or "ALERT" in decision['action']:
             print(f"\033[93m{row_str}\033[0m", flush=True) # Yellow
        else:
             print(row_str, flush=True)
             
        # If critical or anomaly, print explanation
        if (hasattr(category, 'value') and category.value in ["Critical", "High"]) or is_anomaly:
            print(f"   >>> LOGIC: {decision['rationale']}", flush=True)
            print(f"   >>> FACTORS: {', '.join(factors)}", flush=True)
            if is_anomaly:
                 print(f"   >>> ANOMALY: {anomaly_reason}", flush=True)
            print("-" * 100, flush=True)
            
        time.sleep(0.5)

if __name__ == "__main__":
    simulate_pipeline()
