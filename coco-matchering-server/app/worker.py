from celery import Celery
import matchering as mg
import os
from .config import REDIS_URL, OUTPUT_DIR
from .redis_client import update_job

celery_app = Celery("coco_matchering", broker=REDIS_URL, backend=REDIS_URL)

@celery_app.task(bind=True)
def process_track(self, job_id: str, target_path: str, reference_path: str):
    try:
        update_job(job_id, status="processing")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        output_path = os.path.join(OUTPUT_DIR, f"{job_id}_mastered.wav")

        mg.process(
            target=target_path,
            reference=reference_path,
            results=[mg.Result(output_path, subtype="PCM_16")]
        )

        update_job(job_id, status="done", output_file=f"{job_id}_mastered.wav")
    except Exception as e:
        update_job(job_id, status="error", error=str(e))
        raise
