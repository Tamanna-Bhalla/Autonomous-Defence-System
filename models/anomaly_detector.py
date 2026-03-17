from sklearn.ensemble import IsolationForest
import numpy as np
import pandas as pd
from typing import List, Tuple

class AnomalyDetector:
    def __init__(self):
        self.model = IsolationForest(contamination=0.05, random_state=42)
        self.is_fitted = False
        
    def train(self, df: pd.DataFrame):
        """Trains the isolation forest on normal looking data features."""
        # Use generic kinematic features
        features = ['velocity', 'rcs', 'altitude', 'distance']
        self.model.fit(df[features])
        self.is_fitted = True
        
    def check_physics(self, obj_data: dict) -> List[str]:
        """Returns a list of physics violations."""
        issues = []
        
        # Rule 1: High Velocity but Low RCS (Stealth Missile? or Glitch?)
        # If Mach 3+ (>1020 m/s) but RCS < 0.05
        if obj_data['velocity'] > 1020 and obj_data['rcs'] < 0.05:
            issues.append("Physics Violation: Hypersonic speed with negligible RCS")
            
        # Rule 2: Teleportation (improbable distance check - simplified for stateless)
        # Note: In a real system, we'd check delta_distance vs time. 
        # Here we check absolute bounds.
        if obj_data['distance'] <= 0:
            issues.append("Data Error: Invalid Distance")
            
        # Rule 3: Space Altitude
        if obj_data['altitude'] > 25000: # 25km
            issues.append("Physics Warning: Exceeds standard air-breathing ceiling")
            
        return issues
    
    def detect_anomaly(self, obj_data: dict) -> Tuple[bool, str]:
        """
        Returns (is_anomaly, reason)
        """
        # 1. Physics Check
        physics_issues = self.check_physics(obj_data)
        if physics_issues:
            return True, "; ".join(physics_issues)
        
        # 2. Statistical Anomaly
        if self.is_fitted:
            # Use DataFrame to preserve feature names and avoid sklearn warnings
            features_df = pd.DataFrame([{
                'velocity': obj_data['velocity'],
                'rcs': obj_data['rcs'],
                'altitude': obj_data['altitude'],
                'distance': obj_data['distance']
            }])
            pred = self.model.predict(features_df)[0]
            if pred == -1:
                return True, "Statistical Outlier detected by Isolation Forest"
                
        return False, "Normal"
