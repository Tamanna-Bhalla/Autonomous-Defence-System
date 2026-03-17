from enum import Enum
import math
from typing import Tuple, List

class ThreatCategory(Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

class PriorityScorer:
    def __init__(self):
        # Weights for the scoring function
        self.w_distance = 0.3
        self.w_velocity = 0.2
        self.w_type = 0.3
        self.w_heading = 0.2
        
        # Threat Type severity Base scores (0-100)
        self.type_scores = {
            "Missile": 100,
            "Drone": 70,
            "Aircraft": 50,
            "False Alarm": 0
        }

    def calculate_score(self, obj_data: dict, predicted_type: str, confidence: float) -> Tuple[float, ThreatCategory, List[str]]:
        """
        Calculates a deterministic threat score (0-100).
        Returns: (Score, Category, ExplanationFactors)
        """
        # 1. Distance Score (Closer = Higher)
        # Max distance ~50km. If dist < 1km, max score.
        dist = max(obj_data['distance'], 1) # avoid div by zero
        score_dist = 100 * (1 - min(dist / 50000, 1.0))
        
        # 2. Velocity Score (Faster = Higher)
        # Max velocity ~1500 m/s (Mach 4-5)
        vel = obj_data['velocity']
        score_vel = 100 * (min(vel / 1500, 1.0))
        
        # 3. Threat Type Score (Weighted by confidence)
        base_threat = self.type_scores.get(predicted_type, 0)
        score_type = base_threat * confidence
        
        # 4. Heading Score (0 = Head on = 100)
        heading = obj_data['heading']
        # If heading is > 90, it's moving away? Let's say 0-30 is critical.
        # Score = 100 if heading=0, 0 if heading=180
        score_heading = 100 * (1 - (heading / 180))
        
        # Total Weighted Score
        total_score = (
            self.w_distance * score_dist +
            self.w_velocity * score_vel +
            self.w_type * score_type +
            self.w_heading * score_heading
        )
        
        # Categorize
        if total_score >= 80:
            category = ThreatCategory.CRITICAL
        elif total_score >= 60:
            category = ThreatCategory.HIGH
        elif total_score >= 40:
            category = ThreatCategory.MEDIUM
        else:
            category = ThreatCategory.LOW
            
        factors = [
            f"Distance: {dist:.0f}m ({score_dist:.1f}/100)",
            f"Velocity: {vel:.0f}m/s ({score_vel:.1f}/100)",
            f"Type: {predicted_type} ({score_type:.1f}/100)",
            f"Heading: {heading:.1f}deg ({score_heading:.1f}/100)"
        ]
            
        return total_score, category, factors
