"""API de démonstration AmbuLink — données 100 % fictives."""
import logging
import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

logging.basicConfig(level=os.getenv("LOG_LEVEL", "info").upper())
log = logging.getLogger("ambulink")

pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    min_size=1,
    max_size=int(os.getenv("DB_POOL_MAX", "5")),
    kwargs={"row_factory": dict_row},
    open=False,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True, timeout=30)
    log.info("Pool de connexions ouvert")
    yield
    pool.close()


app = FastAPI(title="AmbuLink demo API", version="0.1.0", lifespan=lifespan)
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


class AmbulanceIn(BaseModel):
    plate: str = Field(min_length=3, max_length=16, examples=["TUN-0004"])
    status: Literal["available", "busy", "offline"] = "available"


class PositionIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


@app.get("/health")
def health():
    """Liveness : le process répond (aucun accès base)."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Readiness : la base répond."""
    try:
        with pool.connection() as conn:
            conn.execute("SELECT 1")
    except Exception:
        log.exception("Base indisponible")
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}


@app.get("/ambulances")
def list_ambulances():
    with pool.connection() as conn:
        return conn.execute(
            "SELECT id, plate, status FROM ambulances ORDER BY id"
        ).fetchall()


@app.post("/ambulances", status_code=201)
def create_ambulance(body: AmbulanceIn):
    try:
        with pool.connection() as conn:
            return conn.execute(
                "INSERT INTO ambulances (plate, status) VALUES (%s, %s) "
                "RETURNING id, plate, status",
                (body.plate, body.status),
            ).fetchone()
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="plate already exists")


@app.post("/ambulances/{ambulance_id}/position", status_code=201)
def post_position(ambulance_id: int, body: PositionIn):
    with pool.connection() as conn:
        exists = conn.execute(
            "SELECT 1 FROM ambulances WHERE id = %s", (ambulance_id,)
        ).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="ambulance not found")
        return conn.execute(
            "INSERT INTO positions (ambulance_id, lat, lon) VALUES (%s, %s, %s) "
            "RETURNING id, ambulance_id, lat, lon, recorded_at",
            (ambulance_id, body.lat, body.lon),
        ).fetchone()


@app.get("/ambulances/{ambulance_id}/position")
def last_position(ambulance_id: int):
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT ambulance_id, lat, lon, recorded_at FROM positions "
            "WHERE ambulance_id = %s ORDER BY recorded_at DESC LIMIT 1",
            (ambulance_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="no position yet")
    return row
