import os
import tempfile
import matchering as mg
from celery import Celery
from .config import REDIS_URL
from .redis_client import get_file, store_file, update_job, delete_file

celery_app = Celery("coco_matchering", broker=REDIS_URL, backend=REDIS_URL)

@celery_app.task(bind=True)
def process_track(self, job_id: str, target_key: str, ref_key: str):
    try:
        update_job(job_id, status="processing")

        # Pull files from Redis
        target_bytes = get_file(target_key)
        ref_bytes = get_file(ref_key)

        if not target_bytes:
            raise ValueError("Target file not found in Redis")
        if not ref_bytes:
            raise ValueError("Reference file not found in Redis")

        # Write to temp files for Matchering
        target_ext = os.path.splitext(target_key)[1]
        ref_ext = os.path.splitext(ref_key)[1]

        with tempfile.NamedTemporaryFile(suffix=target_ext, delete=False) as tf:
            tf.write(target_bytes)
            target_path = tf.name

        with tempfile.NamedTemporaryFile(suffix=ref_ext, delete=False) as rf:
            rf.write(ref_bytes)
            ref_path = rf.name

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as of:
            output_path = of.name

        try:
            mg.process(
                target=target_path,
                reference=ref_path,
                results=[mg.Result(output_path, subtype="PCM_16")]
            )

            # Read output and store back in Redis
            with open(output_path, "rb") as f:
                output_bytes = f.read()

            output_key = f"file:{job_id}:output"
            store_file(output_key, output_bytes)
            update_job(job_id, status="done", output_file=output_key)

        finally:
            # Clean up temp files
            for path in [target_path, ref_path, output_path]:
                try:
                    os.unlink(path)
                except Exception:
                    pass

        # Clean up input files from Redis
        delete_file(target_key)
        delete_file(ref_key)

    except Exception as e:
        update_job(job_id, status="error", error=str(e))
        raise
