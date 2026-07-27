from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import init_db
from app.fts import init_fts
from app.routers import (
    systems,
    auth,
    admin_reports,
    admin_tags,
    admin_systems,
    admin_dashboard,
    admin_attachments,
    admin_mindmaps,
)
from app.routers import public_reports, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    init_fts()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Public
app.include_router(systems.router)
app.include_router(public_reports.router)
app.include_router(search.router)
app.include_router(admin_tags.public_router)
app.include_router(auth.router)

# Admin (protected)
app.include_router(admin_reports.router)
app.include_router(admin_tags.router)
app.include_router(admin_systems.router)
app.include_router(admin_dashboard.router)
app.include_router(admin_attachments.router)
app.include_router(admin_mindmaps.router)

# 提供上傳檔案的靜態文件服務
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    if isinstance(exc, (FastAPIHTTPException, StarletteHTTPException)):
        raise exc
    return JSONResponse(status_code=500, content={"detail": str(exc)})
