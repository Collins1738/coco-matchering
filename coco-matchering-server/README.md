# coco-matchering-server

FastAPI + Celery + Redis backend for the Coco Matchering audio mastering service.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env as needed
```

### 3. Start Redis

```bash
# macOS (Homebrew)
brew services start redis

# Or run directly
redis-server
```

### 4. Run the API server

```bash
uvicorn app.main:app --reload
```

API will be available at `http://localhost:8000`.

### 5. Run the Celery worker

In a separate terminal:

```bash
celery -A app.worker.celery_app worker --loglevel=info
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/upload` | Upload target + optional reference track. Returns `job_id`. |
| `GET` | `/status/{job_id}` | Get job status (`queued`, `processing`, `done`, `error`). |
| `GET` | `/download/{job_id}` | Download the mastered WAV when done. |
| `GET` | `/health` | Health check. |

## Upload Parameters

- `target` (required) — The track you want mastered (WAV, MP3, FLAC, AIFF, OGG)
- `reference` (optional) — The reference track to match loudness/tone against

If no reference is uploaded, `DEFAULT_REFERENCE_PATH` in `.env` will be used. If neither is set, the request returns a 400 error.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `UPLOAD_DIR` | `./uploads` | Directory for uploaded input files |
| `OUTPUT_DIR` | `./outputs` | Directory for mastered output files |
| `FILE_TTL_SECONDS` | `3600` | How long job data + files are kept (1 hour) |
| `MAX_FILE_SIZE_MB` | `100` | Max upload file size in MB |
| `DEFAULT_REFERENCE_PATH` | *(empty)* | Path to a default reference track |
