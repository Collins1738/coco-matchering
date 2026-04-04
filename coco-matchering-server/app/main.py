import uuid
import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from .redis_client import set_job, get_job
from .worker import process_track
from .config import UPLOAD_DIR, OUTPUT_DIR, MAX_FILE_SIZE_MB, DEFAULT_REFERENCE_PATH

app = FastAPI(title="Coco Matchering API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".aiff", ".ogg"}

def save_upload(file: UploadFile, job_id: str, suffix: str) -> str:
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext}")
    path = os.path.join(UPLOAD_DIR, f"{job_id}_{suffix}{ext}")
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return path

@app.post("/upload")
async def upload(
    target: UploadFile = File(...),
    reference: UploadFile = File(None)
):
    job_id = str(uuid.uuid4())
    target_path = save_upload(target, job_id, "target")

    # Use default reference if none provided
    default_ref = DEFAULT_REFERENCE_PATH
    if reference:
        reference_path = save_upload(reference, job_id, "reference")
    elif default_ref and os.path.exists(default_ref):
        reference_path = default_ref
    else:
        raise HTTPException(400, "No reference track provided and no default configured.")

    set_job(job_id, {"status": "queued", "output_file": None, "error": None})
    process_track.delay(job_id, target_path, reference_path)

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
    output_path = os.path.join(OUTPUT_DIR, job["output_file"])
    if not os.path.exists(output_path):
        raise HTTPException(404, "Output file not found")
    return FileResponse(
        output_path,
        media_type="audio/wav",
        filename="mastered.wav",
        headers={"Content-Disposition": "attachment; filename=mastered.wav"}
    )

@app.get("/health")
def health():
    return {"status": "ok"}
