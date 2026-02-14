"""Simple in-process job runner using ThreadPoolExecutor.

Jobs are persisted as JSON files on disk at backend/jobs/<job_id>/.
No Celery/Redis required.
"""

from __future__ import annotations

import json
import logging
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from typing import Callable, Optional

logger = logging.getLogger(__name__)

JOBS_DIR = Path(__file__).parent.parent.parent / "jobs"
JOBS_DIR.mkdir(parents=True, exist_ok=True)

_executor = ThreadPoolExecutor(max_workers=4)
_log_streams: dict[str, list[str]] = {}
_log_lock = Lock()


def create_job(
    scenario: str,
    preset: str,
    mode: str,
    pdb_filename: str,
) -> str:
    """Create a new job and return its ID."""
    job_id = uuid.uuid4().hex[:12]
    job_dir = JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    meta = {
        "job_id": job_id,
        "status": "queued",
        "scenario": scenario,
        "preset": preset,
        "mode": mode,
        "pdb_filename": pdb_filename,
        "progress": 0.0,
        "error": None,
        "created_at": time.time(),
    }
    _write_meta(job_id, meta)

    with _log_lock:
        _log_streams[job_id] = []

    return job_id


def submit_job(job_id: str, func: Callable, *args, **kwargs):
    """Submit job function to thread pool."""
    _executor.submit(_run_job_wrapper, job_id, func, *args, **kwargs)


def _run_job_wrapper(job_id: str, func: Callable, *args, **kwargs):
    try:
        update_job_status(job_id, "running", progress=0.0)
        log_message(job_id, "Job started")
        func(job_id, *args, **kwargs)
        update_job_status(job_id, "completed", progress=1.0)
        log_message(job_id, "Job completed successfully")
    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"Job {job_id} failed: {tb}")
        update_job_status(job_id, "failed", error=str(e))
        log_message(job_id, f"Job failed: {e}")


def update_job_status(
    job_id: str,
    status: str,
    progress: Optional[float] = None,
    error: Optional[str] = None,
):
    meta = read_meta(job_id)
    if meta is None:
        return
    meta["status"] = status
    if progress is not None:
        meta["progress"] = progress
    if error is not None:
        meta["error"] = error
    _write_meta(job_id, meta)


def log_message(job_id: str, message: str):
    """Append a log line for SSE streaming."""
    with _log_lock:
        if job_id not in _log_streams:
            _log_streams[job_id] = []
        _log_streams[job_id].append(message)
    logger.info(f"[{job_id}] {message}")


def get_logs(job_id: str, offset: int = 0) -> list[str]:
    """Get log messages starting from offset."""
    with _log_lock:
        logs = _log_streams.get(job_id, [])
        return logs[offset:]


def read_meta(job_id: str) -> Optional[dict]:
    meta_path = JOBS_DIR / job_id / "meta.json"
    if not meta_path.exists():
        return None
    with open(meta_path) as f:
        return json.load(f)


def read_result(job_id: str) -> Optional[dict]:
    result_path = JOBS_DIR / job_id / "result.json"
    if not result_path.exists():
        return None
    with open(result_path) as f:
        return json.load(f)


def write_result(job_id: str, result: dict):
    result_path = JOBS_DIR / job_id / "result.json"
    with open(result_path, "w") as f:
        json.dump(result, f, indent=2)


def get_job_dir(job_id: str) -> Path:
    return JOBS_DIR / job_id


def _write_meta(job_id: str, meta: dict):
    meta_path = JOBS_DIR / job_id / "meta.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)


def cleanup_old_jobs(max_age_hours: int = 24):
    """Remove jobs older than max_age_hours."""
    import shutil
    cutoff = time.time() - max_age_hours * 3600
    for job_dir in JOBS_DIR.iterdir():
        if not job_dir.is_dir():
            continue
        meta = read_meta(job_dir.name)
        if meta and meta.get("created_at", 0) < cutoff:
            shutil.rmtree(job_dir, ignore_errors=True)
            with _log_lock:
                _log_streams.pop(job_dir.name, None)
