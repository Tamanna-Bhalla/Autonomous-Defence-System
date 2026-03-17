import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Config:
    PROJECT_NAME: str = "ADDSS"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    
    CSV_PATH: str = str(BASE_DIR / "synthetic_defence_data.csv")
    MODELS_DIR: str = str(BASE_DIR / "models")
    CLASSIFIER_NAME: str = os.getenv("CLASSIFIER_NAME", "random_forest")
    CLASSIFIER_PKL: str = os.getenv(
        "CLASSIFIER_PKL",
        str(BASE_DIR / "models" / f"{CLASSIFIER_NAME}.pkl"),
    )
    
    # Frontend settings
    FRONTEND_DIR: str = str(BASE_DIR / "frontend")

settings = Config()
