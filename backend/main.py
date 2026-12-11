from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers.auth_router import router as auth_router
from backend.routers.kb_router import router as kb_router
from backend.routers.records_router import router as records_router
from backend.routers.wizard_router import router as wizard_router
from backend.seed_data import ensure_seed_data


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    ensure_seed_data()
    yield


app = FastAPI(title="OnePageCV API", version="0.1.0", lifespan=lifespan)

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
    return {"status": "ok"}
