from fastapi import APIRouter, HTTPException
from app.schemas.defence import DetectionResponse, CountermeasureRequest
from app.services.defence_service import defence_service
from app.core.logging import logger

router = APIRouter()

@router.get("/simulation", response_model=DetectionResponse)
async def get_simulation():
    detection = defence_service.get_simulation_detection()
    if not detection:
        raise HTTPException(status_code=500, detail="Data unavailable")
    return detection

@router.post("/countermeasure")
async def post_countermeasure(request: CountermeasureRequest):
    logger.info(f"Countermeasure request: {request.action} for target {request.target_id}", extra={"target_id": request.target_id, "action": request.action})
    return {"message": "Action queued"}
