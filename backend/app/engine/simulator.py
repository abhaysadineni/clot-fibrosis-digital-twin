"""Simulation orchestrator: runs the full pipeline for a job."""

from __future__ import annotations

import json
from pathlib import Path

from .job_runner import (
    get_job_dir,
    log_message,
    update_job_status,
    write_result,
)
from .ode_models import (
    FIBROSIS_PRESETS,
    THROMBOSIS_PRESETS,
    _apply_mutation_perturbations,
    compute_drivers,
    generate_mechanism_text,
    run_fibrosis,
    run_monte_carlo,
    run_thrombosis,
)
from .pdb_analysis import annotate_pdb, extract_mutation_features
from .report import generate_report_zip


def run_simulation(
    job_id: str,
    pdb_text: str,
    scenario: str,
    preset: str,
    mode: str,
    mutations: list[dict],
):
    """Full simulation pipeline for a single job."""
    job_dir = get_job_dir(job_id)

    # Step 1: Extract mutation features
    log_message(job_id, "Extracting structural features from PDB...")
    update_job_status(job_id, "running", progress=0.1)

    mutation_features = []
    for mut in mutations:
        feats = extract_mutation_features(
            pdb_text,
            mut["residue_number"],
            mut["wildtype"],
            mut["mutant"],
        )
        mutation_features.append(feats.to_dict())

    log_message(job_id, f"Extracted features for {len(mutation_features)} mutation(s)")
    update_job_status(job_id, "running", progress=0.2)

    # Step 2: Get base parameters and apply mutation perturbations
    if scenario == "thrombosis":
        base_params = dict(THROMBOSIS_PRESETS.get(preset, THROMBOSIS_PRESETS["arterial"]))
        run_func = run_thrombosis
    else:
        base_params = dict(FIBROSIS_PRESETS.get(preset, FIBROSIS_PRESETS["liver"]))
        run_func = run_fibrosis

    params = _apply_mutation_perturbations(base_params, mutation_features, scenario)
    log_message(job_id, f"Parameters configured for {scenario}/{preset}")
    update_job_status(job_id, "running", progress=0.3)

    # Step 3: Run ODE simulation
    if mode == "deep":
        log_message(job_id, "Running Monte Carlo ensemble (Deep mode)...")
        update_job_status(job_id, "running", progress=0.35)
        sim_result = run_monte_carlo(run_func, params, n_samples=100, seed=42)
        log_message(job_id, "Monte Carlo complete (100 samples)")
    else:
        log_message(job_id, "Running single ODE solve (Fast mode)...")
        sim_result = run_func(params)
        log_message(job_id, "ODE solve complete")

    update_job_status(job_id, "running", progress=0.6)

    # Step 4: Driver / sensitivity analysis
    log_message(job_id, "Computing sensitivity analysis...")
    drivers = compute_drivers(run_func, params, scenario)
    log_message(job_id, f"Top driver: {drivers[0]['parameter'] if drivers else 'N/A'}")
    update_job_status(job_id, "running", progress=0.75)

    # Step 5: Generate mechanism text
    log_message(job_id, "Generating mechanism explanation...")
    mechanism_text = generate_mechanism_text(
        scenario, preset, sim_result["metrics"], drivers, mutation_features
    )
    update_job_status(job_id, "running", progress=0.85)

    # Step 6: Annotate PDB
    mutation_residues = [m["residue_number"] for m in mutations]
    annotated = annotate_pdb(pdb_text, mutation_residues)

    # Save PDB files
    (job_dir / "input.pdb").write_text(pdb_text)
    (job_dir / "annotated.pdb").write_text(annotated)

    # Compute animation parameters
    curves = sim_result["curves"]
    time_arr = curves.get("time", [])
    if scenario == "thrombosis":
        growth_signal = curves.get("fibrin", [0])
    else:
        growth_signal = curves.get("collagen", [0])

    max_signal = max(growth_signal) if growth_signal else 1.0
    animation_params = {
        "growth_rate": max_signal / max(1, len(time_arr)),
        "saturation": max_signal,
        "scenario": scenario,
    }

    # Step 7: Build result
    result = {
        "job_id": job_id,
        "status": "completed",
        "scenario": scenario,
        "preset": preset,
        "mode": mode,
        "curves": sim_result["curves"],
        "metrics": sim_result["metrics"],
        "drivers": drivers,
        "mechanism_text": mechanism_text,
        "mutation_features": mutation_features,
        "animation_params": animation_params,
    }

    write_result(job_id, result)
    update_job_status(job_id, "running", progress=0.9)

    # Step 8: Generate report ZIP
    log_message(job_id, "Generating report ZIP...")
    generate_report_zip(job_dir, result, pdb_text, annotated, mutation_features)
    update_job_status(job_id, "running", progress=0.95)

    log_message(job_id, "All outputs ready")
