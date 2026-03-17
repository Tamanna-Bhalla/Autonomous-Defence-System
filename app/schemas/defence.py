from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class PriorityCategory(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class RadarObject(BaseModel):
    id: int
    rcs: float
    velocity: float
    altitude: float
    distance: float
    heading: float
    visual_conf: float
    is_spoofed: int

class Classification(BaseModel):
    predicted_class: str
    confidence: float

class Analysis(BaseModel):
    priority_score: float
    priority_category: PriorityCategory
    factors: List[str]
    is_anomaly: bool
    anomaly_reason: Optional[str] = None

class Decision(BaseModel):
    action: str
    rationale: str
    timestamp: str

class DetectionResponse(BaseModel):
    object: RadarObject
    classification: Classification
    analysis: Analysis
    decision: Decision

class CountermeasureRequest(BaseModel):
    action: str
    target_id: int
