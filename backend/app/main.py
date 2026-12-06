from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.routers import admin, auth, channels, health, me, pages, studio, videos
from app.services.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceError,
    UnauthorizedError,
)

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
api.include_router(videos.router)
api.include_router(channels.router)
api.include_router(auth.router)
api.include_router(me.router)
api.include_router(studio.router)
api.include_router(admin.router)
api.include_router(pages.router)
app.include_router(api)


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, error: ServiceError) -> JSONResponse:
    """The one place where service errors become HTTP responses.

    Services raise plain Python exceptions and know nothing about HTTP;
    the body has the same shape as FastAPI's own errors: {"detail": ...}.
    """
    if isinstance(error, UnauthorizedError):
        # The header tells clients which kind of credentials this API expects.
        return JSONResponse(
            status_code=401,
            content={"detail": str(error)},
            headers={"WWW-Authenticate": "Bearer"},
        )
    if isinstance(error, ForbiddenError):
        status = 403
    elif isinstance(error, NotFoundError):
        status = 404
    elif isinstance(error, ConflictError):
        status = 409
    else:
        status = 400
    return JSONResponse(status_code=status, content={"detail": str(error)})


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, error: IntegrityError) -> JSONResponse:
    """A database constraint refused a write.

    Services check for duplicates first and give a precise message. This is
    the safety net for two requests that pass that check at the same moment:
    the unique constraint stops the second, and it gets a 409, not a 500.
    """
    return JSONResponse(
        status_code=409, content={"detail": "That conflicts with something that already exists."}
    )
