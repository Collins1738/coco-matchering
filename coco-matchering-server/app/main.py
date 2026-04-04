import uuid
import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from .redis_client import set_job, get_job, store_file, get_file
from .worker import process_track
from .config import MAX_FILE_SIZE_MB, DEFAULT_REFERENCE_PATH

app = FastAPI(title="Coco Matchering API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".aiff", ".ogg"}

def read_upload(file: UploadFile) -> tuple[bytes, str]:
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext}")
    data = file.file.read()
    return data, ext

@app.post("/upload")
async def upload(
    target: UploadFile = File(...),
    reference: UploadFile = File(None)
):
    job_id = str(uuid.uuid4())

    # Store target in Redis
    target_bytes, target_ext = read_upload(target)
    target_key = f"file:{job_id}:target{target_ext}"
    store_file(target_key, target_bytes)

    # Store reference in Redis (or use bundled default)
    if reference:
        ref_bytes, ref_ext = read_upload(reference)
        ref_key = f"file:{job_id}:reference{ref_ext}"
        store_file(ref_key, ref_bytes)
    elif DEFAULT_REFERENCE_PATH and os.path.exists(DEFAULT_REFERENCE_PATH):
        # Read the bundled default and store it in Redis for the worker
        with open(DEFAULT_REFERENCE_PATH, "rb") as f:
            ref_bytes = f.read()
        ref_ext = os.path.splitext(DEFAULT_REFERENCE_PATH)[1].lower()
        ref_key = f"file:{job_id}:reference{ref_ext}"
        store_file(ref_key, ref_bytes)
    else:
        raise HTTPException(400, "No reference track provided and no default configured.")

    set_job(job_id, {"status": "queued", "output_file": None, "error": None})
    process_track.delay(job_id, target_key, ref_key)

    return {"job_id": job_id}

@app.get("/status/{job_id}")
def status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job

@app.get("/download/{job_id}")
def download(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "done":
        raise HTTPException(400, f"Job not ready: {job['status']}")

    output_key = f"file:{job_id}:output"
    data = get_file(output_key)
    if not data:
        raise HTTPException(404, "Output file not found or expired")

    return StreamingResponse(
        iter([data]),
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=mastered.wav"}
    )

@app.get("/health")
def health():
    return {"status": "ok"}
