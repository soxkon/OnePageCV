from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.config import ROOT_DIR
from backend.routers.auth_router import router as auth_router
from backend.routers.kb_router import router as kb_router
from backend.routers.records_router import router as records_router
from backend.routers.wizard_router import router as wizard_router
from backend.seed_data import ensure_seed_data


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    ensure_seed_data()
    yield


app = FastAPI(title="OnePageCV API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(kb_router)
app.include_router(records_router)
app.include_router(wizard_router)


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "version": "2.0.0"}


DIST_DIR = (ROOT_DIR / "frontend" / "dist").resolve()
if DIST_DIR.is_dir():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        if full_path:
            candidate = (DIST_DIR / full_path).resolve()
            if candidate.is_relative_to(DIST_DIR) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
