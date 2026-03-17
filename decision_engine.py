from typing import Dict, Any, Tuple
import datetime

class DecisionEngine:
    def __init__(self):
        self.history = []

    def evaluate_action(self, threat_score: float, category: str, threat_type: str, is_anomaly: bool) -> Tuple[str, str]:
        """
        Returns (Action, Rationale)
        """
        # Rule 0: Anomalies
        if is_anomaly:
            return "FLAG ANOMALY", "Signal detected as anomaly/spoofing. Verify sensor integrity."
            
        # Rule 1: Critical Threats
        if category == "Critical":
            if threat_type in ["Missile", "Aircraft"]:
                return "ESCALATE TO COMMAND", f"Critical {threat_type} inbound with high threat score ({threat_score:.1f}). Immediate human review required."
            else:
                 return "RAISE ALERT", f"Critical {threat_type} detected. Priority high."
        
        # Rule 2: High Threats
        if category == "High":
             return "RAISE ALERT", f"High priority {threat_type} tracking. Prepare for engagement if hostile intent confirmed."
             
        # Rule 3: Medium/Low
        if category == "Medium":
            return "MONITOR", f"Tracking {threat_type}. Continue surveillance."
            
        return "LOG", "Low priority object. No action required."
        
    def process_decision(self, detection_id: int, threat_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Full decision pipeline step for one object.
        """
        category = threat_data['priority_category']
        if hasattr(category, 'value'):
            category_str = category.value
        else:
            category_str = str(category)

        action, rationale = self.evaluate_action(
            threat_data['priority_score'],
            category_str,
            threat_data['predicted_class'],
            threat_data['is_anomaly']
        )
        
        decision = {
            "timestamp": datetime.datetime.now().isoformat(),
            "id": detection_id,
            "action": action,
            "rationale": rationale,
            "details": threat_data
        }
        
        self.history.append(decision)
        return decision
