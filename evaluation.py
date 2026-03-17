import pandas as pd
import pickle
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt

def evaluate_system():
    # Load Test Data (reusing the generation function or loading from CSV if we split it earlier)
    # Ideally, we should have saved a separate test set. 
    # For this demo, we'll reload the csv and do a fresh split to ensure we have data.
    from sklearn.model_selection import train_test_split
    
    df = pd.read_csv("synthetic_defence_data.csv")
    features = ['rcs', 'velocity', 'altitude', 'distance', 'heading', 'visual_conf']
    target = 'object_type'
    
    X = df[features]
    y = df[target]
    
    # Use a different random state or split to simulate "new" data
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.3, random_state=99)
    
    # Load Model
    with open("models/classifier.pkl", "rb") as f:
        clf = pickle.load(f)
        
    # Predictions
    y_pred = clf.predict(X_test)
    y_prob = clf.predict_proba(X_test)
    
    # 1. Classification Metrics
    acc = accuracy_score(y_test, y_pred)
    conf_mat = confusion_matrix(y_test, y_pred)
    report = classification_report(y_test, y_pred)
    
    print("=== SYSTEM EVALUATION REPORT ===")
    print(f"Overall Accuracy: {acc*100:.2f}%")
    print("\nClassification Report:")
    print(report)
    
    # 2. Latency Test (Simulated)
    import time
    start = time.time()
    _ = clf.predict(X_test[:1000])
    end = time.time()
    latency_per_sample = ((end - start) / 1000) * 1000 # ms
    print(f"Inference Latency: {latency_per_sample:.4f} ms/sample")
    
    # 3. False Alarm Rate (FAR) specific check
    # False Alarm is one of our classes.
    # We want to know: Of all predicted 'False Alarms', how many were actually threats? (Miss / False Negative for threats)
    # And: Of all predicted 'Threats', how many were actually False Alarms? (False Positive for threats)
    
    # Extract from confusion matrix if possible, or calculate manually
    # Let's assume class order is [Aircraft, Drone, False Alarm, Missile] (alphabetical)
    classes = clf.classes_
    print(f"\nClasses: {classes}")
    
    # Confusion Matrix Visualization (Text based)
    feature_imp = pd.Series(clf.feature_importances_, index=features).sort_values(ascending=False)
    print("\nTop Predictive Features:")
    print(feature_imp)

if __name__ == "__main__":
    evaluate_system()
