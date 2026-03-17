from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.api.defence import router as defence_router
from app.core.config import settings
from app.core.logging import logger

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json"
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include Routers
    app.include_router(defence_router, prefix=settings.API_V1_STR)

    # Health Check
    @app.get("/healthz", tags=["Health"])
    async def healthz():
        return {"status": "ok", "version": settings.VERSION}

    # Static Files & Frontend
    if os.path.exists(settings.FRONTEND_DIR):
        app.mount("/static", StaticFiles(directory=settings.FRONTEND_DIR), name="static")
        
        @app.get("/")
        async def index():
            index_path = os.path.join(settings.FRONTEND_DIR, "index.html")
            if os.path.exists(index_path):
                return FileResponse(index_path)
            return {"message": "Frontend index.html not found"}
            
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting ADDSS Server...")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
