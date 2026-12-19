import json
import logging
import time
import uuid
import os
import psycopg2
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("taskflow")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.propagate = False

app = FastAPI(title="TaskFlow API")



class TaskCreate(BaseModel):
    title: str


def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "taskflow"),
        user=os.getenv("DB_USER", "taskflow_user"),
        password=os.getenv("DB_PASSWORD", "change_me"),
    )
@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = req_id
    logger.info(json.dumps({
        "request_id": req_id,
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": duration_ms,
    }))
    return response

@app.on_event("startup")
def init_db():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tasks (
                        id SERIAL PRIMARY KEY,
                        title TEXT NOT NULL
                    );
                    """
                )
            conn.commit()
        logger.info("Database initialized successfully.")
    except Exception as exc:
        logger.error(f"Database init failed: {exc}")


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return {"status": "ok", "db": "connected"}
    except Exception as exc:
        logger.error(f"Healthcheck failed: {exc}")
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.get("/tasks")
def list_tasks():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, title FROM tasks ORDER BY id DESC;")
            rows = cur.fetchall()
    return [{"id": r[0], "title": r[1]} for r in rows]


@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title;",
                (task.title,),
            )
            row = cur.fetchone()
        conn.commit()
    logger.info(f"Created task id={row[0]}")
    return {"id": row[0], "title": row[1]}
