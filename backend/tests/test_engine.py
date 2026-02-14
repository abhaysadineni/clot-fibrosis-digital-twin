"""Unit tests for the digital twin scientific engine."""

import json
import tempfile
from pathlib import Path

import numpy as np
import pytest

from app.engine.ode_models import (
    FIBROSIS_PRESETS,
    THROMBOSIS_PRESETS,
    compute_drivers,
    generate_mechanism_text,
    run_fibrosis,
    run_monte_carlo,
    run_thrombosis,
)
from app.engine.pdb_analysis import (
    annotate_pdb,
    compute_neighbor_count,
    compute_solvent_exposure,
    extract_mutation_features,
    parse_pdb,
)
from app.engine.report import generate_report_zip

SAMPLE_PDB = Path(__file__).parent.parent.parent / "sample_data" / "sample_helix.pdb"


@pytest.fixture
def pdb_text():
    return SAMPLE_PDB.read_text()


# ─── PDB Analysis Tests ───


class TestPDBParsing:
    def test_parse_pdb_returns_residues(self, pdb_text):
        residues = parse_pdb(pdb_text)
        assert len(residues) > 0
        assert all(r.res_seq > 0 for r in residues)

    def test_parse_pdb_has_atoms(self, pdb_text):
        residues = parse_pdb(pdb_text)
        for r in residues:
            assert len(r.atoms) > 0

    def test_parse_pdb_ca_atoms(self, pdb_text):
        residues = parse_pdb(pdb_text)
        ca_count = sum(1 for r in residues if r.ca_atom is not None)
        assert ca_count == len(residues)


class TestMutationFeatures:
    def test_extract_basic_features(self, pdb_text):
        feats = extract_mutation_features(pdb_text, 3, "LEU", "ARG")
        assert feats.residue_number == 3
        assert feats.wildtype == "LEU"
        assert feats.mutant == "ARG"
        assert isinstance(feats.neighbor_count, int)
        assert 0.0 <= feats.solvent_exposure <= 1.0
        assert 0.0 <= feats.burial_score <= 1.0

    def test_charge_change(self, pdb_text):
        # GLU(-1) -> LYS(+1) = charge change of +2
        feats = extract_mutation_features(pdb_text, 5, "GLU", "LYS")
        assert feats.charge_change == pytest.approx(2.0)

    def test_hydrophobicity_change(self, pdb_text):
        # ALA(1.8) -> ARG(-4.5) = -6.3
        feats = extract_mutation_features(pdb_text, 1, "ALA", "ARG")
        assert feats.hydrophobicity_change == pytest.approx(-6.3)

    def test_to_dict(self, pdb_text):
        feats = extract_mutation_features(pdb_text, 3, "LEU", "ARG")
        d = feats.to_dict()
        assert "residue_number" in d
        assert "charge_change" in d
        assert "burial_score" in d

    def test_neighbor_count_non_negative(self, pdb_text):
        residues = parse_pdb(pdb_text)
        for r in residues:
            count = compute_neighbor_count(residues, r.res_seq)
            assert count >= 0

    def test_solvent_exposure_range(self):
        assert compute_solvent_exposure(0) == 1.0
        assert compute_solvent_exposure(15) == 0.0
        assert 0.0 <= compute_solvent_exposure(7) <= 1.0


class TestAnnotatePDB:
    def test_annotate_marks_residues(self, pdb_text):
        annotated = annotate_pdb(pdb_text, [3, 5])
        assert "REMARK 999" in annotated
        assert "3,5" in annotated
        # Check B-factor is set to 99.99 for residue 3
        for line in annotated.splitlines():
            if line.startswith("ATOM"):
                try:
                    res_seq = int(line[22:26].strip())
                    bfac = float(line[60:66].strip())
                    if res_seq in (3, 5):
                        assert bfac == pytest.approx(99.99)
                except (ValueError, IndexError):
                    pass


# ─── ODE Model Tests ───


class TestThrombosisModel:
    def test_output_shape(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_thrombosis(params)
        assert "curves" in result
        assert "metrics" in result
        assert len(result["curves"]["time"]) == 300
        assert len(result["curves"]["thrombin"]) == 300
        assert len(result["curves"]["fibrin"]) == 300

    def test_thrombin_non_negative(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_thrombosis(params)
        assert all(v >= 0 for v in result["curves"]["thrombin"])

    def test_fibrin_monotonic_trend(self):
        """Fibrin should generally increase over time (net growth)."""
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_thrombosis(params)
        fibrin = result["curves"]["fibrin"]
        # Check that final > initial (overall growth)
        assert fibrin[-1] > fibrin[0]

    def test_metrics_present(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_thrombosis(params)
        assert "peak_thrombin" in result["metrics"]
        assert "occlusion_index" in result["metrics"]
        assert result["metrics"]["peak_thrombin"] > 0

    def test_venous_vs_arterial(self):
        art = run_thrombosis(dict(THROMBOSIS_PRESETS["arterial"]))
        ven = run_thrombosis(dict(THROMBOSIS_PRESETS["venous"]))
        # Arterial should have higher peak due to shear modifier
        assert art["metrics"]["peak_thrombin"] > ven["metrics"]["peak_thrombin"]


class TestFibrosisModel:
    def test_output_shape(self):
        params = dict(FIBROSIS_PRESETS["liver"])
        result = run_fibrosis(params)
        assert len(result["curves"]["time"]) == 300
        assert len(result["curves"]["collagen"]) == 300

    def test_collagen_non_negative(self):
        params = dict(FIBROSIS_PRESETS["liver"])
        result = run_fibrosis(params)
        assert all(v >= 0 for v in result["curves"]["collagen"])

    def test_collagen_grows(self):
        params = dict(FIBROSIS_PRESETS["liver"])
        result = run_fibrosis(params)
        assert result["curves"]["collagen"][-1] > result["curves"]["collagen"][0]

    def test_metrics_present(self):
        params = dict(FIBROSIS_PRESETS["liver"])
        result = run_fibrosis(params)
        assert "fibrotic_burden_index" in result["metrics"]
        assert "final_collagen" in result["metrics"]


class TestMonteCarlo:
    def test_mc_produces_bands(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_monte_carlo(run_thrombosis, params, n_samples=10, seed=42)
        assert "thrombin_p10" in result["curves"]
        assert "thrombin_p90" in result["curves"]
        # P10 should be <= median <= P90 (mostly)
        for i in range(len(result["curves"]["thrombin"])):
            p10 = result["curves"]["thrombin_p10"][i]
            med = result["curves"]["thrombin"][i]
            p90 = result["curves"]["thrombin_p90"][i]
            assert p10 <= p90 + 1e-6  # Allow tiny float errors


class TestDriverAnalysis:
    def test_drivers_ranked(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        drivers = compute_drivers(run_thrombosis, params, "thrombosis")
        assert len(drivers) == 5
        # Should be sorted descending by sensitivity
        for i in range(len(drivers) - 1):
            assert drivers[i]["sensitivity"] >= drivers[i + 1]["sensitivity"]


class TestMechanismText:
    def test_generates_text(self):
        params = dict(THROMBOSIS_PRESETS["arterial"])
        result = run_thrombosis(params)
        drivers = compute_drivers(run_thrombosis, params, "thrombosis")
        text = generate_mechanism_text(
            "thrombosis", "arterial", result["metrics"], drivers, []
        )
        assert "Thrombosis" in text
        assert "Disclaimer" in text.lower() or "disclaimer" in text.lower()


# ─── Report ZIP Tests ───


class TestReportZIP:
    def test_zip_contains_all_files(self, pdb_text):
        import zipfile
        with tempfile.TemporaryDirectory() as tmpdir:
            job_dir = Path(tmpdir)
            result = {
                "scenario": "thrombosis",
                "preset": "arterial",
                "mode": "fast",
                "curves": {"time": [0, 1, 2], "thrombin": [0, 1, 2]},
                "metrics": {"peak_thrombin": 10.0},
                "drivers": [],
                "mechanism_text": "test",
            }
            annotated = annotate_pdb(pdb_text, [3])
            zip_path = generate_report_zip(
                job_dir, result, pdb_text, annotated, []
            )
            assert zip_path.exists()

            with zipfile.ZipFile(zip_path) as zf:
                names = zf.namelist()
                assert "report.json" in names
                assert "curves.csv" in names
                assert "input.pdb" in names
                assert "annotated.pdb" in names
                assert "README_result.txt" in names
