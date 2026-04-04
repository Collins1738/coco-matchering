import json
import redis
from .config import REDIS_URL, FILE_TTL_SECONDS

r = redis.from_url(REDIS_URL, decode_responses=False)  # binary mode for file bytes

# ── Job metadata (stored as JSON string) ──────────────────────────────────────

def set_job(job_id: str, data: dict):
    r.setex(f"job:{job_id}", FILE_TTL_SECONDS, json.dumps(data))

def get_job(job_id: str):
    val = r.get(f"job:{job_id}")
    return json.loads(val) if val else None

def update_job(job_id: str, **kwargs):
    job = get_job(job_id)
    if job:
        job.update(kwargs)
        set_job(job_id, job)

# ── File bytes ─────────────────────────────────────────────────────────────────

def store_file(key: str, data: bytes):
    r.setex(key, FILE_TTL_SECONDS, data)

def get_file(key: str) -> bytes | None:
    return r.get(key)

def delete_file(key: str):
    r.delete(key)
