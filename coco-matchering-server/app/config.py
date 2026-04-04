import os
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./outputs")
FILE_TTL_SECONDS = int(os.getenv("FILE_TTL_SECONDS", 3600))  # 1 hour
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 100))
DEFAULT_REFERENCE_PATH = os.getenv("DEFAULT_REFERENCE_PATH", "/app/references/default.mp3")
