import pandas as pd
import pickle
import os
from typing import Optional, Dict, Any
from app.core.config import settings
from app.core.logging import logger
from app.schemas.defence import DetectionResponse, RadarObject, Classification, Analysis, Decision, PriorityCategory

# Original model imports
from models.prioritizer import PriorityScorer
from models.anomaly_detector import AnomalyDetector
from decision_engine import DecisionEngine

class DefenceService:
    def __init__(self):
        self.features = ["rcs", "velocity", "altitude", "distance", "heading", "visual_conf"]
        self._load_resources()
        self.scorer = PriorityScorer()
        self.engine = DecisionEngine()
        self.anomaly_detector = AnomalyDetector()
        self._train_anomaly_detector()

    def _load_resources(self):
        self.df = pd.DataFrame()
        try:
            if os.path.exists(settings.CSV_PATH):
                self.df = pd.read_csv(settings.CSV_PATH)
                logger.info(f"Loaded {len(self.df)} rows from {settings.CSV_PATH}")
        except Exception as e:
            logger.error(f"Failed to load CSV: {e}")

        self.clf = None
        try:
            if os.path.exists(settings.CLASSIFIER_PKL):
                with open(settings.CLASSIFIER_PKL, "rb") as f:
                    self.clf = pickle.load(f)
                logger.info(f"Classifier loaded successfully from {settings.CLASSIFIER_PKL}")
            else:
                logger.warning(
                    f"Classifier file not found at {settings.CLASSIFIER_PKL}. Classification will fall back to Unknown."
                )
        except Exception as e:
            logger.error(f"Error loading classifier: {e}")

    def _train_anomaly_detector(self):
        try:
            if not self.df.empty:
                self.anomaly_detector.train(self.df)
                logger.info("Anomaly detector trained")
        except Exception as e:
            logger.error(f"Error training anomaly detector: {e}")

    def get_simulation_detection(self) -> Optional[DetectionResponse]:
        if self.df.empty:
            return None
        
        row = self.df.sample(n=1).iloc[0].to_dict()
        return self.process_object(row)

    def process_object(self, obj_data: Dict[str, Any]) -> DetectionResponse:
        # 1. Map to Pydantic for validation
        radar_obj = RadarObject(**obj_data)

        # 2. Classification
        pred_class = "Unknown"
        confidence = 0.0
        if self.clf is not None:
            try:
                features_df = pd.DataFrame([{c: getattr(radar_obj, c) for c in self.features}])
                pred = self.clf.predict(features_df)
                pred_class = str(pred[0])
                if hasattr(self.clf, "predict_proba"):
                    probs = self.clf.predict_proba(features_df)
                    confidence = float(max(probs[0]))
                else:
                    confidence = 1.0
            except Exception as e:
                logger.warning(f"Prediction failed: {e}")

        # 3. Anomaly Detection
        try:
            is_anom, anom_reason = self.anomaly_detector.detect_anomaly(obj_data)
        except Exception as e:
            is_anom, anom_reason = False, f"Error: {e}"

        # 4. Scoring
        try:
            score, category, factors = self.scorer.calculate_score(obj_data, pred_class, confidence)
            # Map enum or string to our PriorityCategory enum
            cat_value = category.value if hasattr(category, 'value') else str(category)
            priority_cat = PriorityCategory(cat_value)
        except Exception as e:
            logger.error(f"Scoring failed: {e}")
            score, priority_cat, factors = 0.0, PriorityCategory.LOW, [f"Error: {e}"]

        # 5. Decision
        threat_info = {
            "predicted_class": pred_class,
            "confidence": confidence,
            "priority_score": float(score),
            "priority_category": priority_cat.value,
            "is_anomaly": bool(is_anom),
            "anomaly_reason": anom_reason,
            "factors": factors
        }
        
        decision_raw = self.engine.process_decision(radar_obj.id, threat_info)
        
        return DetectionResponse(
            object=radar_obj,
            classification=Classification(predicted_class=pred_class, confidence=confidence),
            analysis=Analysis(
                priority_score=float(score),
                priority_category=priority_cat,
                factors=factors,
                is_anomaly=bool(is_anom),
                anomaly_reason=anom_reason
            ),
            decision=Decision(
                action=decision_raw.get('action', 'NONE'),
                rationale=decision_raw.get('rationale', 'N/A'),
                timestamp=str(decision_raw.get('timestamp', ''))
            )
        )

# Singleton
defence_service = DefenceService()
