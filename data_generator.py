import numpy as np
import pandas as pd
import random
from dataclasses import dataclass
from typing import List, Tuple

# Constants for Simulation
NUM_SAMPLES = 5000
GRID_SIZE = 100
MAX_DISTANCE = 50000  # meters
MAX_ALTITUDE = 15000  # meters

@dataclass
class DefenseObject:
    id: int
    object_type: str  # 'Drone', 'Missile', 'Aircraft', 'False Alarm'
    distance: float   # meters
    altitude: float   # meters
    velocity: float   # m/s
    rcs: float # radar cross section (m^2)
    heading: float # degrees (0-180, where 0 is directly towards asset)
    visual_conf: float # 0-1, simulated image classifier confidence
    is_spoofed: bool = False

def generate_synthetic_data(num_samples: int = NUM_SAMPLES) -> pd.DataFrame:
    """Generates synthetic sensor data for ADDSS training."""
    
    data = []
    
    for i in range(num_samples):
        # Determine specific class distribution
        prob = random.random()
        
        if prob < 0.4:
            obj_type = "False Alarm"
        elif prob < 0.65:
            obj_type = "Aircraft"
        elif prob < 0.85:
            obj_type = "Drone"
        else:
            obj_type = "Missile"
            
        # Feature Generation Logic based on Physics constraints
        
        # 1. RCS (Radar Cross Section)
        if obj_type == "Drone":
            rcs = random.uniform(0.01, 0.5)
        elif obj_type == "Missile":
            rcs = random.uniform(0.1, 1.0)
        elif obj_type == "Aircraft":
            rcs = random.uniform(2.0, 50.0) # Larger RCS
        else: # False Alarm (Birds, Clouds, Noise)
            rcs = random.uniform(0.001, 2.0)
            
        # 2. Velocity (m/s)
        if obj_type == "Drone":
            velocity = random.uniform(0, 50) # Slow
        elif obj_type == "Missile":
            velocity = random.uniform(300, 1500) # Fast to Hypersonic
        elif obj_type == "Aircraft":
            velocity = random.uniform(100, 400)
        else:
            velocity = random.uniform(0, 100) # Wind, Birds
            
        # 3. Altitude and Distance (Randomized within range)
        altitude = random.uniform(0, MAX_ALTITUDE)
        distance = random.uniform(500, MAX_DISTANCE)
        
        # 4. Heading (0 = head-on threat)
        # Missiles usually have aggressive headings
        if obj_type == "Missile":
            heading = random.uniform(0, 30)
        else:
            heading = random.uniform(0, 180)

        # 5. Visual Confirmation Confidence (Simulating a CNN output)
        if obj_type == "False Alarm":
             # Low visual confidence for structured objects
            visual_conf = random.uniform(0.0, 0.4)
        else:
            # Higher confidence if it's a real object
            visual_conf = random.uniform(0.6, 0.99)
            
        # 6. Spoofed Signal Injection (Anomaly)
        is_spoofed = False
        # Inject occasional physical anomalies (e.g., massive velocity but 0 rcs)
        if random.random() < 0.05: # 5% are spoofed/decoys
            is_spoofed = True
            if random.random() < 0.5:
                # Decoy Case 1: High velocity, tiny RCS (Imitating stealth missile but physically impossible stats)
                velocity = random.uniform(2000, 5000) 
            else:
                # Decoy Case 2: Teleportation/Jitter (Simulated by 0 distance suddenly)
                distance = random.uniform(0, 100) 
                
        
        entry = {
            "id": i,
            "object_type": obj_type,
            "rcs": rcs,
            "velocity": velocity,
            "altitude": altitude,
            "distance": distance,
            "heading": heading,
            "visual_conf": visual_conf,
            "is_spoofed": 1 if is_spoofed else 0
        }
        data.append(entry)
        
    return pd.DataFrame(data)

if __name__ == "__main__":
    print("Generating synthetic Defence Data...")
    df = generate_synthetic_data()
    print(f"Generated {len(df)} samples.")
    print(df.groupby("object_type").mean(numeric_only=True))
    
    # Save to CSV
    df.to_csv("synthetic_defence_data.csv", index=False)
    print("Saved to 'synthetic_defence_data.csv'")
