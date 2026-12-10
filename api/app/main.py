"""FastAPI entrypoint: pool lifecycle on startup, health endpoint."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import db
from app.config import get_settings
from app.testruns import router as testruns_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO)
    db.open_engine(get_settings())
    try:
        yield
    finally:
        db.close_engine()


app = FastAPI(title="test-viewer API", lifespan=lifespan)
app.include_router(testruns_router)

# The browser app calls this API directly (SHU-153 §1) — no BFF proxy —
# so cross-origin reads must be allowed explicitly. Read-only: the API's
# only write path is the multipart POST, which browsers never send
# cross-origin without a preflight.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list,
    # GET reads + the POST upload the detail page's upload modal sends
    # (SHU-154 §5). Still no credentials: the origins list is the gate.
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    allow_credentials=False,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
