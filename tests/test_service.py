import pytest
from app.services.defence_service import DefenceService
from app.schemas.defence import DetectionResponse, PriorityCategory

def test_defence_service_initialization():
    service = DefenceService()
    assert service.scorer is not None
    assert service.engine is not None
    assert service.anomaly_detector is not None

def test_process_object_valid_data():
    service = DefenceService()
    sample_data = {
        "id": 999,
        "rcs": 0.5,
        "velocity": 300.0,
        "altitude": 5000.0,
        "distance": 15000.0,
        "heading": 180.0,
        "visual_conf": 0.8,
        "is_spoofed": 0
    }
    
    response = service.process_object(sample_data)
    
    assert isinstance(response, DetectionResponse)
    assert response.object.id == 999
    assert response.analysis.priority_score >= 0
    assert isinstance(response.analysis.priority_category, PriorityCategory)
    assert response.decision.action is not None

def test_simulation_detection():
    service = DefenceService()
    if not service.df.empty:
        detection = service.get_simulation_detection()
        assert isinstance(detection, DetectionResponse)
    else:
        pytest.skip("CSV data not available for simulation test")
