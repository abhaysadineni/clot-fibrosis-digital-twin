"""API routes for simulation jobs."""

from __future__ import annotations

import asyncio
import csv
import io
import time
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from ..engine.job_runner import (
    create_job,
    get_job_dir,
    get_logs,
    read_meta,
    read_result,
    submit_job,
)
from ..engine.simulator import run_simulation
from ..models.schemas import JobMeta, JobResult, Scenario

router = APIRouter(prefix="/api", tags=["simulation"])

MAX_PDB_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_PDB_EXTENSIONS = {".pdb", ".ent"}


def _validate_pdb(content: str) -> str:
    """Basic PDB validation."""
    has_atom = False
    for line in content.splitlines()[:5000]:
        if line.startswith("ATOM") or line.startswith("HETATM"):
            has_atom = True
            break
    if not has_atom:
        raise HTTPException(400, "Invalid PDB file: no ATOM records found")
    return content


def _parse_variant_csv(content: str) -> list[dict]:
    """Parse variant CSV file."""
    mutations = []
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        try:
            mutations.append({
                "residue_number": int(row["residue_number"]),
                "wildtype": row["wildtype"].strip().upper(),
                "mutant": row["mutant"].strip().upper(),
            })
        except (KeyError, ValueError) as e:
            raise HTTPException(400, f"Invalid variant CSV row: {e}")
    return mutations


@router.post("/jobs", response_model=JobMeta)
async def create_simulation_job(
    pdb_file: UploadFile = File(...),
    scenario: str = Form(...),
    preset: str = Form(...),
    mode: str = Form("fast"),
    variant_file: UploadFile | None = File(None),
    mutation_residue: int | None = Form(None),
    mutation_wildtype: str | None = Form(None),
    mutation_mutant: str | None = Form(None),
):
    """Submit a new simulation job."""
    # Validate scenario
    if scenario not in ("thrombosis", "fibrosis"):
        raise HTTPException(400, "Scenario must be 'thrombosis' or 'fibrosis'")

    # Validate preset
    valid_presets = {
        "thrombosis": ["arterial", "venous"],
        "fibrosis": ["liver", "lung", "kidney"],
    }
    if preset not in valid_presets.get(scenario, []):
        raise HTTPException(400, f"Invalid preset '{preset}' for scenario '{scenario}'")

    if mode not in ("fast", "deep"):
        raise HTTPException(400, "Mode must be 'fast' or 'deep'")

    # Read and validate PDB
    pdb_content = await pdb_file.read()
    if len(pdb_content) > MAX_PDB_SIZE:
        raise HTTPException(400, "PDB file too large (max 50 MB)")
    pdb_text = pdb_content.decode("utf-8", errors="replace")
    pdb_text = _validate_pdb(pdb_text)

    # Parse mutations
    mutations = []
    if variant_file and variant_file.filename:
        csv_content = (await variant_file.read()).decode("utf-8", errors="replace")
        mutations = _parse_variant_csv(csv_content)

    if mutation_residue and mutation_wildtype and mutation_mutant:
        mutations.append({
            "residue_number": mutation_residue,
            "wildtype": mutation_wildtype.strip().upper(),
            "mutant": mutation_mutant.strip().upper(),
        })

    # Create job
    job_id = create_job(scenario, preset, mode, pdb_file.filename or "upload.pdb")

    # Save PDB to job dir
    job_dir = get_job_dir(job_id)
    (job_dir / "input.pdb").write_text(pdb_text)

    # Submit to thread pool
    submit_job(
        job_id,
        run_simulation,
        pdb_text=pdb_text,
        scenario=scenario,
        preset=preset,
        mode=mode,
        mutations=mutations,
    )

    meta = read_meta(job_id)
    return meta


@router.get("/jobs/{job_id}", response_model=JobMeta)
async def get_job_status(job_id: str):
    """Get job status and metadata."""
    meta = read_meta(job_id)
    if meta is None:
        raise HTTPException(404, "Job not found")
    return meta


@router.get("/jobs/{job_id}/result")
async def get_job_result(job_id: str):
    """Get full job result."""
    meta = read_meta(job_id)
    if meta is None:
        raise HTTPException(404, "Job not found")
    if meta["status"] not in ("completed",):
        raise HTTPException(400, f"Job is {meta['status']}, not completed")

    result = read_result(job_id)
    if result is None:
        raise HTTPException(500, "Result file missing")
    return result


@router.get("/jobs/{job_id}/pdb/{filename}")
async def get_pdb_file(job_id: str, filename: str):
    """Serve PDB files for the Mol* viewer."""
    if filename not in ("input.pdb", "annotated.pdb"):
        raise HTTPException(400, "Invalid filename")

    file_path = get_job_dir(job_id) / filename
    if not file_path.exists():
        raise HTTPException(404, "File not found")

    return FileResponse(
        file_path,
        media_type="chemical/x-pdb",
        headers={"Access-Control-Allow-Origin": "*"},
    )


@router.get("/jobs/{job_id}/report")
async def download_report(job_id: str):
    """Download the report ZIP file."""
    zip_path = get_job_dir(job_id) / "report.zip"
    if not zip_path.exists():
        raise HTTPException(404, "Report not yet generated")

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"digital_twin_report_{job_id}.zip",
    )


@router.get("/jobs/{job_id}/logs")
async def stream_logs(job_id: str):
    """SSE endpoint to stream job logs in real-time."""
    meta = read_meta(job_id)
    if meta is None:
        raise HTTPException(404, "Job not found")

    async def event_generator():
        offset = 0
        max_wait = 300  # 5 minute timeout
        start = time.time()

        while time.time() - start < max_wait:
            new_logs = get_logs(job_id, offset)
            for msg in new_logs:
                yield f"data: {msg}\n\n"
                offset += 1

            current_meta = read_meta(job_id)
            if current_meta and current_meta.get("status") in ("completed", "failed"):
                progress = current_meta.get("progress", 1.0)
                status = current_meta["status"]
                yield f"event: status\ndata: {status}|{progress}\n\n"
                break
            else:
                progress = current_meta.get("progress", 0) if current_meta else 0
                yield f"event: progress\ndata: {progress}\n\n"

            await asyncio.sleep(0.5)

        yield "event: done\ndata: stream_end\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )
