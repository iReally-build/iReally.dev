from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import health

app = FastAPI(title="iReally.dev API")

# The web app runs on a different origin (port) in development, so the
# browser needs CORS permission to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Every route lives under /api/v1; new routers get included here.
api = APIRouter(prefix="/api/v1")
api.include_router(health.router)
app.include_router(api)
