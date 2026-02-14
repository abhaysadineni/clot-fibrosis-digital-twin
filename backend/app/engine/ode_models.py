"""Mechanistic ODE models for thrombosis and fibrosis simulation.

Thrombosis Model (simplified coagulation cascade):
  - Factor X activation → Thrombin generation → Fibrin polymerization
  - Inspired by Hockin et al. (2002) simplified coagulation models
  - Three coupled ODEs with Hill-type kinetics

Fibrosis Model (TGF-β/SMAD signaling):
  - TGF-β → SMAD activation → Fibroblast proliferation → ECM/Collagen deposition
  - Inspired by Wynn & Ramalingam (2012) fibrosis mechanisms
  - Four coupled ODEs with saturation kinetics

Both models produce time-series curves and summary metrics.
Mutation features perturb kinetic parameters to model variant impact.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.integrate import solve_ivp

# ─── Preset parameter sets ───


THROMBOSIS_PRESETS = {
    "arterial": {
        "k_activation": 0.15,      # Factor X activation rate
        "k_thrombin": 0.08,         # Thrombin generation rate
        "k_fibrin": 0.05,           # Fibrin polymerization rate
        "K_m": 5.0,                 # Michaelis constant
        "n_hill": 3.0,              # Hill coefficient (cooperativity)
        "k_decay_thrombin": 0.02,   # Thrombin decay (antithrombin)
        "k_decay_fibrin": 0.005,    # Fibrin degradation (fibrinolysis)
        "factor_x_init": 10.0,      # Initial Factor X concentration
        "shear_modifier": 1.3,      # Arterial shear stress effect
    },
    "venous": {
        "k_activation": 0.10,
        "k_thrombin": 0.06,
        "k_fibrin": 0.04,
        "K_m": 6.0,
        "n_hill": 2.5,
        "k_decay_thrombin": 0.015,
        "k_decay_fibrin": 0.004,
        "factor_x_init": 10.0,
        "shear_modifier": 0.8,
    },
}

FIBROSIS_PRESETS = {
    "liver": {
        "k_tgfb": 0.12,            # TGF-β production rate
        "k_smad": 0.08,            # SMAD phosphorylation rate
        "k_fibroblast": 0.05,      # Fibroblast activation rate
        "k_collagen": 0.03,        # Collagen deposition rate
        "K_tgfb": 4.0,             # TGF-β saturation constant
        "k_decay_tgfb": 0.03,      # TGF-β clearance
        "k_decay_smad": 0.02,      # SMAD dephosphorylation
        "k_decay_fibro": 0.01,     # Fibroblast apoptosis
        "k_remodel": 0.002,        # ECM remodeling/degradation
        "inflammation": 1.0,       # Baseline inflammation
    },
    "lung": {
        "k_tgfb": 0.14,
        "k_smad": 0.09,
        "k_fibroblast": 0.06,
        "k_collagen": 0.035,
        "K_tgfb": 3.5,
        "k_decay_tgfb": 0.025,
        "k_decay_smad": 0.02,
        "k_decay_fibro": 0.008,
        "k_remodel": 0.0015,
        "inflammation": 1.2,
    },
    "kidney": {
        "k_tgfb": 0.11,
        "k_smad": 0.07,
        "k_fibroblast": 0.04,
        "k_collagen": 0.025,
        "K_tgfb": 5.0,
        "k_decay_tgfb": 0.035,
        "k_decay_smad": 0.025,
        "k_decay_fibro": 0.012,
        "k_remodel": 0.0025,
        "inflammation": 0.9,
    },
}


def _apply_mutation_perturbations(
    params: dict, mutation_features: list[dict], scenario: str
) -> dict:
    """Perturb ODE parameters based on mutation structural features.

    The mapping from structural features to kinetic perturbations:
    - Charge change → affects activation rate (electrostatic interactions)
    - Hydrophobicity change → affects binding/folding stability
    - Burial score → buried mutations have stronger effects
    - Size change → affects steric compatibility
    """
    p = dict(params)
    if not mutation_features:
        return p

    total_perturbation = 0.0
    for feat in mutation_features:
        charge_effect = abs(feat.get("charge_change", 0)) * 0.15
        hydro_effect = abs(feat.get("hydrophobicity_change", 0)) * 0.02
        burial_weight = 0.5 + feat.get("burial_score", 0.5)
        size_effect = abs(feat.get("size_change", 0)) / 200.0
        perturbation = (charge_effect + hydro_effect + size_effect) * burial_weight
        total_perturbation += perturbation

    total_perturbation = min(total_perturbation, 0.8)

    if scenario == "thrombosis":
        p["k_activation"] *= (1.0 + total_perturbation * 0.5)
        p["k_thrombin"] *= (1.0 + total_perturbation * 0.3)
        p["k_decay_thrombin"] *= max(0.3, 1.0 - total_perturbation * 0.4)
        p["n_hill"] = max(1.5, p["n_hill"] - total_perturbation * 0.5)
    else:
        p["k_tgfb"] *= (1.0 + total_perturbation * 0.4)
        p["k_smad"] *= (1.0 + total_perturbation * 0.3)
        p["k_collagen"] *= (1.0 + total_perturbation * 0.5)
        p["k_remodel"] *= max(0.3, 1.0 - total_perturbation * 0.3)

    return p


# ─── Thrombosis ODE ───


def _thrombosis_ode(t, y, p):
    """Simplified coagulation cascade ODE system.

    Variables:
      y[0] = Xa  (activated Factor X)
      y[1] = Th  (thrombin)
      y[2] = Fb  (fibrin)

    Equations inspired by simplified Hockin-Mann model.
    """
    Xa, Th, Fb = y
    shear = p["shear_modifier"]

    # Factor X activation (stimulus-driven, decays as consumed)
    dXa = (p["k_activation"] * shear * p["factor_x_init"] /
            (1 + Xa / p["K_m"])) - 0.01 * Xa

    # Thrombin generation (Hill kinetics on Xa, with positive feedback)
    thrombin_gen = p["k_thrombin"] * (Xa ** p["n_hill"]) / (p["K_m"] ** p["n_hill"] + Xa ** p["n_hill"])
    feedback = 1.0 + 0.3 * Th / (2.0 + Th)  # Thrombin positive feedback
    dTh = thrombin_gen * feedback * shear - p["k_decay_thrombin"] * Th

    # Fibrin polymerization (thrombin-dependent)
    dFb = p["k_fibrin"] * Th / (1.0 + Th * 0.1) - p["k_decay_fibrin"] * Fb

    return [dXa, dTh, dFb]


def run_thrombosis(params: dict, t_end: float = 600.0, n_points: int = 300) -> dict:
    """Run thrombosis simulation, return curves and metrics."""
    y0 = [0.1, 0.0, 0.0]
    t_span = (0, t_end)
    t_eval = np.linspace(0, t_end, n_points)

    sol = solve_ivp(
        _thrombosis_ode, t_span, y0, args=(params,),
        t_eval=t_eval, method="RK45", max_step=1.0,
    )

    time = sol.t.tolist()
    xa = np.maximum(sol.y[0], 0).tolist()
    thrombin = np.maximum(sol.y[1], 0).tolist()
    fibrin = np.maximum(sol.y[2], 0).tolist()

    # Metrics
    peak_thrombin = float(max(thrombin))
    peak_thrombin_time = float(time[np.argmax(thrombin)])
    final_fibrin = float(fibrin[-1])

    # Time to threshold (thrombin > 50% of peak)
    threshold = peak_thrombin * 0.5
    time_to_threshold = t_end
    for i, val in enumerate(thrombin):
        if val >= threshold:
            time_to_threshold = float(time[i])
            break

    # Occlusion index (integral of fibrin, normalized)
    fibrin_arr = np.array(fibrin)
    occlusion_index = float(np.trapz(fibrin_arr, sol.t) / (t_end * max(1, final_fibrin)))
    occlusion_index = min(1.0, occlusion_index)

    return {
        "curves": {
            "time": time,
            "thrombin": thrombin,
            "fibrin": fibrin,
            "factor_xa": xa,
        },
        "metrics": {
            "peak_thrombin": round(peak_thrombin, 3),
            "peak_thrombin_time_s": round(peak_thrombin_time, 1),
            "final_fibrin": round(final_fibrin, 3),
            "time_to_threshold_s": round(time_to_threshold, 1),
            "occlusion_index": round(occlusion_index, 4),
        },
    }


# ─── Fibrosis ODE ───


def _fibrosis_ode(t, y, p):
    """Simplified TGF-β/SMAD fibrosis ODE system.

    Variables:
      y[0] = TGFb   (TGF-β concentration)
      y[1] = SMAD   (phosphorylated SMAD)
      y[2] = Fibro  (activated fibroblasts)
      y[3] = Coll   (collagen / ECM deposition)
    """
    TGFb, SMAD, Fibro, Coll = y
    infl = p["inflammation"]

    # TGF-β production (inflammation-driven, with autocrine feedback)
    dTGFb = p["k_tgfb"] * infl * (1 + 0.2 * Fibro / (1 + Fibro)) - p["k_decay_tgfb"] * TGFb

    # SMAD phosphorylation (TGF-β dependent, saturating)
    dSMAD = p["k_smad"] * TGFb / (p["K_tgfb"] + TGFb) - p["k_decay_smad"] * SMAD

    # Fibroblast activation (SMAD-dependent)
    dFibro = p["k_fibroblast"] * SMAD / (1 + SMAD * 0.1) - p["k_decay_fibro"] * Fibro

    # Collagen deposition (fibroblast-driven, minus remodeling)
    dColl = p["k_collagen"] * Fibro - p["k_remodel"] * Coll

    return [dTGFb, dSMAD, dFibro, dColl]


def run_fibrosis(params: dict, t_end: float = 720.0, n_points: int = 300) -> dict:
    """Run fibrosis simulation, return curves and metrics."""
    y0 = [0.5, 0.0, 0.1, 0.0]
    t_span = (0, t_end)
    t_eval = np.linspace(0, t_end, n_points)

    sol = solve_ivp(
        _fibrosis_ode, t_span, y0, args=(params,),
        t_eval=t_eval, method="RK45", max_step=1.0,
    )

    time = sol.t.tolist()
    tgfb = np.maximum(sol.y[0], 0).tolist()
    smad = np.maximum(sol.y[1], 0).tolist()
    fibroblasts = np.maximum(sol.y[2], 0).tolist()
    collagen = np.maximum(sol.y[3], 0).tolist()

    # Metrics
    peak_tgfb = float(max(tgfb))
    peak_smad = float(max(smad))
    final_collagen = float(collagen[-1])

    # Fibrotic burden index
    coll_arr = np.array(collagen)
    fibrotic_burden = float(np.trapz(coll_arr, sol.t) / (t_end * max(1e-6, final_collagen + 1)))
    fibrotic_burden = min(1.0, fibrotic_burden)

    return {
        "curves": {
            "time": time,
            "tgfb": tgfb,
            "smad": smad,
            "fibroblasts": fibroblasts,
            "collagen": collagen,
        },
        "metrics": {
            "peak_tgfb": round(peak_tgfb, 3),
            "peak_smad": round(peak_smad, 3),
            "final_collagen": round(final_collagen, 3),
            "fibrotic_burden_index": round(fibrotic_burden, 4),
        },
    }


# ─── Monte Carlo for Deep mode ───


def run_monte_carlo(
    run_func,
    base_params: dict,
    n_samples: int = 100,
    noise_scale: float = 0.1,
    seed: int = 42,
) -> dict:
    """Run Monte Carlo over parameter uncertainty, producing confidence bands."""
    rng = np.random.RandomState(seed)
    all_results = []
    param_keys = [k for k, v in base_params.items() if isinstance(v, (int, float))]

    for i in range(n_samples):
        perturbed = dict(base_params)
        for k in param_keys:
            factor = 1.0 + rng.normal(0, noise_scale)
            factor = max(0.1, min(3.0, factor))
            perturbed[k] = base_params[k] * factor
        result = run_func(perturbed)
        all_results.append(result)

    # Compute median and confidence bands for each curve
    base_result = run_func(base_params)
    curve_keys = list(base_result["curves"].keys())
    curves_with_bands = {"time": base_result["curves"]["time"]}

    for ck in curve_keys:
        if ck == "time":
            continue
        all_traces = np.array([r["curves"][ck] for r in all_results])
        curves_with_bands[ck] = np.median(all_traces, axis=0).tolist()
        curves_with_bands[f"{ck}_p10"] = np.percentile(all_traces, 10, axis=0).tolist()
        curves_with_bands[f"{ck}_p90"] = np.percentile(all_traces, 90, axis=0).tolist()

    # Aggregate metrics
    metric_keys = list(base_result["metrics"].keys())
    metrics_agg = {}
    for mk in metric_keys:
        vals = [r["metrics"][mk] for r in all_results]
        metrics_agg[mk] = round(float(np.median(vals)), 4)
        metrics_agg[f"{mk}_p10"] = round(float(np.percentile(vals, 10)), 4)
        metrics_agg[f"{mk}_p90"] = round(float(np.percentile(vals, 90)), 4)

    return {"curves": curves_with_bands, "metrics": metrics_agg}


# ─── Driver analysis ───


def compute_drivers(
    run_func, base_params: dict, scenario: str
) -> list[dict]:
    """Sensitivity analysis: perturb each parameter ±20% and measure impact on key metric."""
    if scenario == "thrombosis":
        target_metric = "peak_thrombin"
    else:
        target_metric = "final_collagen"

    base_result = run_func(base_params)
    base_val = base_result["metrics"][target_metric]

    sensitivities = []
    param_keys = [k for k, v in base_params.items() if isinstance(v, (int, float))]

    for pk in param_keys:
        # +20%
        p_up = dict(base_params)
        p_up[pk] = base_params[pk] * 1.2
        val_up = run_func(p_up)["metrics"][target_metric]

        # -20%
        p_down = dict(base_params)
        p_down[pk] = base_params[pk] * 0.8
        val_down = run_func(p_down)["metrics"][target_metric]

        sensitivity = abs(val_up - val_down) / max(1e-9, abs(base_val))
        direction = "increases" if val_up > val_down else "decreases"

        sensitivities.append({
            "parameter": pk,
            "sensitivity": round(sensitivity, 4),
            "direction": direction,
            "description": _param_description(pk),
        })

    sensitivities.sort(key=lambda x: x["sensitivity"], reverse=True)
    return sensitivities[:5]


def _param_description(param_name: str) -> str:
    descriptions = {
        "k_activation": "Factor X activation rate (initiation)",
        "k_thrombin": "Thrombin generation rate",
        "k_fibrin": "Fibrin polymerization rate",
        "K_m": "Michaelis constant (enzyme saturation)",
        "n_hill": "Hill coefficient (cooperativity)",
        "k_decay_thrombin": "Antithrombin clearance rate",
        "k_decay_fibrin": "Fibrinolytic degradation rate",
        "factor_x_init": "Initial Factor X concentration",
        "shear_modifier": "Hemodynamic shear stress modifier",
        "k_tgfb": "TGF-β production rate",
        "k_smad": "SMAD phosphorylation rate",
        "k_fibroblast": "Fibroblast activation rate",
        "k_collagen": "Collagen deposition rate",
        "K_tgfb": "TGF-β receptor saturation constant",
        "k_decay_tgfb": "TGF-β clearance rate",
        "k_decay_smad": "SMAD dephosphorylation rate",
        "k_decay_fibro": "Fibroblast apoptosis rate",
        "k_remodel": "ECM remodeling/degradation rate",
        "inflammation": "Baseline tissue inflammation level",
    }
    return descriptions.get(param_name, param_name)


# ─── Mechanism text generation ───


def generate_mechanism_text(
    scenario: str, preset: str, metrics: dict,
    drivers: list[dict], mutation_features: list[dict],
) -> str:
    """Generate deterministic mechanism explanation from templates (NOT LLM)."""
    lines = []

    if scenario == "thrombosis":
        lines.append(f"## Thrombosis Mechanism Analysis ({preset.title()} Scenario)")
        lines.append("")
        lines.append(
            f"This simulation models a simplified coagulation cascade under "
            f"**{preset}** hemodynamic conditions. "
            f"The cascade proceeds through Factor X activation, thrombin burst "
            f"generation (Hill kinetics, n={metrics.get('n_hill', '~3')}), and "
            f"subsequent fibrin polymerization."
        )
        lines.append("")

        pt = metrics.get("peak_thrombin", 0)
        if pt > 15:
            lines.append(
                f"**Risk Assessment:** Peak thrombin of **{pt} nM** exceeds the "
                f"high-risk threshold (>15 nM). The thrombin burst occurs at "
                f"**{metrics.get('peak_thrombin_time_s', '?')} seconds**, indicating "
                f"rapid clot initiation."
            )
        elif pt > 8:
            lines.append(
                f"**Risk Assessment:** Peak thrombin of **{pt} nM** falls in the "
                f"moderate-risk range (8–15 nM). Clot formation is expected but "
                f"may be manageable with anticoagulation."
            )
        else:
            lines.append(
                f"**Risk Assessment:** Peak thrombin of **{pt} nM** is within the "
                f"low-risk range (<8 nM). Spontaneous thrombus resolution is more likely."
            )

        oi = metrics.get("occlusion_index", 0)
        lines.append(
            f"\nThe **occlusion index** of **{oi}** reflects the cumulative fibrin "
            f"burden relative to vessel capacity."
        )
    else:
        lines.append(f"## Fibrosis Mechanism Analysis ({preset.title()} Scenario)")
        lines.append("")
        lines.append(
            f"This simulation models TGF-β–driven fibrogenesis in **{preset}** tissue. "
            f"The signaling cascade proceeds: TGF-β → SMAD phosphorylation → "
            f"myofibroblast activation → collagen/ECM deposition."
        )
        lines.append("")

        fc = metrics.get("final_collagen", 0)
        if fc > 5:
            lines.append(
                f"**Risk Assessment:** Final collagen deposition of **{fc}** "
                f"indicates significant ECM accumulation, consistent with advanced fibrosis "
                f"(METAVIR F3–F4 equivalent in liver context)."
            )
        elif fc > 2:
            lines.append(
                f"**Risk Assessment:** Final collagen deposition of **{fc}** "
                f"suggests moderate fibrotic remodeling "
                f"(METAVIR F1–F2 equivalent in liver context)."
            )
        else:
            lines.append(
                f"**Risk Assessment:** Final collagen deposition of **{fc}** "
                f"suggests minimal fibrotic change. Tissue architecture is likely preserved."
            )

        fbi = metrics.get("fibrotic_burden_index", 0)
        lines.append(
            f"\nThe **fibrotic burden index** of **{fbi}** integrates cumulative "
            f"ECM deposition over the simulation window."
        )

    # Driver analysis section
    if drivers:
        lines.append("\n### Key Drivers of Risk")
        for i, d in enumerate(drivers[:5], 1):
            lines.append(
                f"{i}. **{d['description']}** (sensitivity: {d['sensitivity']}) — "
                f"{d['direction']} risk when elevated"
            )

    # Mutation impact section
    if mutation_features:
        lines.append("\n### Variant Impact Assessment")
        for mf in mutation_features:
            impact_score = (
                abs(mf.get("charge_change", 0)) * 0.3 +
                abs(mf.get("hydrophobicity_change", 0)) * 0.05 +
                mf.get("burial_score", 0) * 0.4 +
                abs(mf.get("size_change", 0)) / 200.0
            )
            severity = "high" if impact_score > 0.5 else "moderate" if impact_score > 0.2 else "low"

            lines.append(
                f"- **{mf['wildtype']}{mf['residue_number']}{mf['mutant']}**: "
                f"Predicted impact: **{severity}**. "
                f"Charge Δ={mf.get('charge_change', 0):+.1f}, "
                f"Hydrophobicity Δ={mf.get('hydrophobicity_change', 0):+.1f}, "
                f"Burial={mf.get('burial_score', 0):.2f}."
            )

    lines.append("")
    lines.append(
        "*Disclaimer: Research/education prototype. "
        "Not clinical decision support. Model parameters are literature-inspired "
        "but not calibrated to individual patient data.*"
    )

    return "\n".join(lines)
