"""
Deterministic analysis, consistency export, and high-DPI chart generator for:
Student Housing & KYK Policy Explorer: Tashkent vs. Turkish University Cities.

Author: Amirbek Raxmatillayev
Reads:  data/housing_dataset.json
Writes: data/analysis_output.json
        data/dashboard_data.js
        charts/chart1_coverage.png
        charts/chart2_rent_burden.png
        charts/chart3_tashkent_simulator.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CHARTS_DIR = ROOT / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# Cohesive publication palette (matches web OKLCH tokens & PDF theme)
COLORS = {
    "canvas": "#FFFFFF",
    "panel": "#F4F7F9",
    "grid": "#D8E2EA",
    "ink": "#121D26",
    "ink_muted": "#41505E",
    "petrol": "#154563",      # Türkiye / KYK public beds
    "petrol_light": "#4A7C9B",
    "ochre": "#B85314",       # Tashkent focus / unmet private pressure
    "ochre_soft": "#E2A679",  # Shared rent / softer warning bar
    "teal": "#126B68",        # PBSA / policy target
    "slate": "#647686",
}


def convert_to_usd(amount_local: float, currency: str, fx: dict[str, Any]) -> float:
    if currency == "UZS":
        return amount_local / fx["usd_uzs"]
    if currency == "TRY":
        return amount_local / fx["usd_try"]
    if currency == "USD":
        return amount_local
    raise ValueError(f"Unsupported currency: {currency}")


def simulate_tashkent_policy(
    tashkent: dict[str, Any],
    constants: dict[str, Any],
    target_public_coverage_pct: float,
    pbsa_beds_added: int,
    monthly_budget_usd: float = 160.0,
) -> dict[str, Any]:
    """
    Transparent accounting model for Tashkent full-time student housing.
    Holds unit costs fixed (no unestimated rent-supply elasticity):
      - Public dorm bed: $24.7/mo (~300,000 UZS)
      - Licensed PBSA bed: $115.0/mo (~1.40M UZS)
      - Unregulated private shared room (2-way split of IMRI $400 1-room): $200.0/mo
    """
    campus_students = tashkent["campus_students"]
    current_public_beds = tashkent["public_dorm_beds"]
    non_family_share = constants["uzbekistan_non_family_housing_share"]
    non_family_need = round(campus_students * non_family_share)

    public_dorm_usd = tashkent["dorm_fee_mid_usd"]
    pbsa_usd = float(constants["tashkent_pbsa_monthly_usd"])
    private_shared_usd = tashkent["rent_shared_usd"]
    entry_wage_usd = tashkent["entry_wage_usd"]
    subsidy_usd = tashkent["rent_subsidy_usd"]

    # Baseline metrics
    baseline_unmet = max(0, non_family_need - current_public_beds)
    baseline_weighted_cost = (
        current_public_beds * public_dorm_usd + baseline_unmet * private_shared_usd
    ) / non_family_need
    baseline_burden_pct = (baseline_weighted_cost / entry_wage_usd) * 100.0

    # Target scenario (avoid rounding artifact when target matches current baseline)
    baseline_cov_pct = (current_public_beds / campus_students) * 100.0
    if target_public_coverage_pct <= round(baseline_cov_pct, 1) + 1e-9:
        target_public_beds = current_public_beds
    else:
        target_public_beds = max(
            current_public_beds,
            round(campus_students * (target_public_coverage_pct / 100.0)),
        )
    new_public_beds = max(0, target_public_beds - current_public_beds)

    public_occupied = min(non_family_need, target_public_beds)
    remaining_after_public = max(0, non_family_need - public_occupied)
    pbsa_occupied = min(remaining_after_public, max(0, int(pbsa_beds_added)))
    unmet_deficit = max(0, remaining_after_public - pbsa_occupied)

    total_managed_beds = public_occupied + pbsa_occupied
    managed_need_coverage_pct = (total_managed_beds / non_family_need) * 100.0
    total_campus_coverage_pct = ((target_public_beds + pbsa_beds_added) / campus_students) * 100.0

    deficit_reduction_beds = baseline_unmet - unmet_deficit
    deficit_reduction_pct = (
        (deficit_reduction_beds / baseline_unmet) * 100.0 if baseline_unmet > 0 else 0.0
    )

    scenario_weighted_cost = (
        public_occupied * public_dorm_usd
        + pbsa_occupied * pbsa_usd
        + unmet_deficit * private_shared_usd
    ) / non_family_need
    scenario_burden_pct = (scenario_weighted_cost / entry_wage_usd) * 100.0

    monthly_saving_usd = baseline_weighted_cost - scenario_weighted_cost
    burden_relief_pp = baseline_burden_pct - scenario_burden_pct

    # Budget affordability check
    private_after_subsidy = max(0.0, private_shared_usd - subsidy_usd)
    affordable_tiers = []
    if monthly_budget_usd >= public_dorm_usd:
        affordable_tiers.append("State Dorm ($25)")
    if monthly_budget_usd >= pbsa_usd:
        affordable_tiers.append("Licensed PBSA ($115)")
    if monthly_budget_usd >= private_after_subsidy:
        affordable_tiers.append("Shared Flat w/ 1 BHM Voucher ($164)")
    if monthly_budget_usd >= private_shared_usd:
        affordable_tiers.append("Shared 1-Room Flat ($200)")
    if monthly_budget_usd >= tashkent["rent_1br_usd"]:
        affordable_tiers.append("Solo 1-Room Flat ($400)")

    gap_vs_shared_usd = max(0.0, private_shared_usd - monthly_budget_usd)
    gap_vs_pbsa_usd = max(0.0, pbsa_usd - monthly_budget_usd)

    return {
        "target_public_coverage_pct": round(target_public_coverage_pct, 1),
        "pbsa_beds_added": int(pbsa_beds_added),
        "monthly_budget_usd": round(monthly_budget_usd, 1),
        "non_family_need_students": non_family_need,
        "baseline_unmet_deficit": baseline_unmet,
        "target_public_beds": target_public_beds,
        "new_public_beds_required": new_public_beds,
        "public_occupied": public_occupied,
        "pbsa_occupied": pbsa_occupied,
        "total_managed_beds": total_managed_beds,
        "unmet_deficit": unmet_deficit,
        "deficit_reduction_beds": deficit_reduction_beds,
        "deficit_reduction_pct": round(deficit_reduction_pct, 1),
        "managed_need_coverage_pct": round(managed_need_coverage_pct, 1),
        "total_campus_coverage_pct": round(total_campus_coverage_pct, 1),
        "baseline_weighted_cost_usd": round(baseline_weighted_cost, 1),
        "scenario_weighted_cost_usd": round(scenario_weighted_cost, 1),
        "monthly_saving_per_student_usd": round(monthly_saving_usd, 1),
        "annual_saving_per_student_usd": round(monthly_saving_usd * 10.0, 0),  # 10-month academic year
        "baseline_burden_pct": round(baseline_burden_pct, 1),
        "scenario_burden_pct": round(scenario_burden_pct, 1),
        "burden_relief_pp": round(burden_relief_pp, 1),
        "gap_vs_shared_usd": round(gap_vs_shared_usd, 1),
        "gap_vs_pbsa_usd": round(gap_vs_pbsa_usd, 1),
        "affordable_tiers": affordable_tiers,
    }


def compute_analysis(raw: dict[str, Any]) -> dict[str, Any]:
    fx = raw["metadata"]["exchange_rates"]
    constants = raw["metadata"]["methodology_constants"]

    # Enrich national benchmarks
    nat_out: dict[str, Any] = {}
    for key, b in raw["national_benchmarks"].items():
        item = dict(b)
        curr = b["currency"]
        item["dorm_coverage_pct"] = round((b["public_dorm_beds"] / b["campus_students"]) * 100.0, 1)
        item["dorm_fee_min_usd"] = round(convert_to_usd(b["dorm_fee_min_local"], curr, fx), 1)
        item["dorm_fee_max_usd"] = round(convert_to_usd(b["dorm_fee_max_local"], curr, fx), 1)
        if key == "turkiye":
            item["dorm_fee_2026_27_usd"] = [
                round(convert_to_usd(v, curr, fx), 1) for v in b["dorm_fee_2026_27_range_local"]
            ]
            item["meal_subsidy_monthly_usd"] = round(
                convert_to_usd(b["meal_subsidy_monthly_local"], curr, fx), 1
            )
            item["net_min_wage_usd"] = round(convert_to_usd(b["net_min_wage_local"], curr, fx), 1)
        else:
            item["dorm_fee_standard_usd"] = round(
                convert_to_usd(b["dorm_fee_standard_local"], curr, fx), 1
            )
            item["rent_subsidy_tashkent_usd"] = round(
                convert_to_usd(b["rent_subsidy_tashkent_local"], curr, fx), 1
            )
            item["statutory_min_wage_usd"] = round(
                convert_to_usd(b["statutory_min_wage_local"], curr, fx), 1
            )
            item["national_avg_wage_usd"] = round(
                convert_to_usd(b["national_avg_wage_local"], curr, fx), 1
            )
        nat_out[key] = item

    # Enrich city rows
    cities_out: list[dict[str, Any]] = []
    for c in raw["cities"]:
        item = dict(c)
        curr = c["currency"]
        coverage_pct = (c["public_dorm_beds"] / c["campus_students"]) * 100.0
        coverage_total_pct = (c["public_dorm_beds"] / c["total_enrolled_students"]) * 100.0

        rent_1br_usd = (
            float(c["rent_1br_usd_direct"])
            if c.get("rent_1br_usd_direct") is not None
            else convert_to_usd(c["rent_1br_local"], curr, fx)
        )
        rent_shared_local = c["rent_1br_local"] * constants["shared_room_split_factor"]
        rent_shared_usd = rent_1br_usd * constants["shared_room_split_factor"]

        entry_wage_usd = convert_to_usd(c["entry_wage_local"], curr, fx)
        statutory_min_wage_usd = convert_to_usd(c["statutory_min_wage_local"], curr, fx)
        rent_1br_to_wage_pct = (c["rent_1br_local"] / c["entry_wage_local"]) * 100.0
        rent_shared_to_wage_pct = (rent_shared_local / c["entry_wage_local"]) * 100.0

        dorm_fee_min_usd = convert_to_usd(c["dorm_fee_min_local"], curr, fx)
        dorm_fee_max_usd = convert_to_usd(c["dorm_fee_max_local"], curr, fx)
        dorm_fee_mid_local = (c["dorm_fee_min_local"] + c["dorm_fee_max_local"]) / 2.0
        dorm_fee_mid_usd = (dorm_fee_min_usd + dorm_fee_max_usd) / 2.0
        dorm_fee_to_wage_pct = (dorm_fee_mid_local / c["entry_wage_local"]) * 100.0

        item.update(
            {
                "dorm_coverage_pct": round(coverage_pct, 1),
                "dorm_coverage_total_enrolled_pct": round(coverage_total_pct, 1),
                "rent_1br_usd": round(rent_1br_usd, 2),
                "rent_shared_local": round(rent_shared_local),
                "rent_shared_usd": round(rent_shared_usd, 2),
                "entry_wage_usd": round(entry_wage_usd, 1),
                "statutory_min_wage_usd": round(statutory_min_wage_usd, 1),
                "rent_1br_to_wage_pct": round(rent_1br_to_wage_pct, 1),
                "rent_shared_to_wage_pct": round(rent_shared_to_wage_pct, 1),
                "dorm_fee_min_usd": round(dorm_fee_min_usd, 1),
                "dorm_fee_max_usd": round(dorm_fee_max_usd, 1),
                "dorm_fee_mid_usd": round(dorm_fee_mid_usd, 1),
                "dorm_fee_to_wage_pct": round(dorm_fee_to_wage_pct, 1),
                "rent_subsidy_usd": round(
                    convert_to_usd(constants["tashkent_rent_subsidy_bhm_uzs"], "UZS", fx), 1
                )
                if c["id"] == "tashkent"
                else 0.0,
            }
        )
        if c["id"] == "tashkent":
            item["city_avg_wage_usd"] = round(convert_to_usd(c["city_avg_wage_local"], curr, fx), 1)
            item["rent_1br_to_city_avg_wage_pct"] = round(
                (c["rent_1br_local"] / c["city_avg_wage_local"]) * 100.0, 1
            )
            item["rent_1br_to_statutory_min_pct"] = round(
                (c["rent_1br_local"] / c["statutory_min_wage_local"]) * 100.0, 1
            )
            non_fam = round(c["campus_students"] * constants["uzbekistan_non_family_housing_share"])
            item["non_family_need_est"] = non_fam
            item["unmet_bed_deficit_est"] = max(0, non_fam - c["public_dorm_beds"])
            item["need_coverage_pct"] = round((c["public_dorm_beds"] / non_fam) * 100.0, 1)
            item["subsidy_share_of_1br_pct"] = round(
                (constants["tashkent_rent_subsidy_bhm_uzs"] / c["rent_1br_local"]) * 100.0, 1
            )
            item["subsidy_share_of_shared_pct"] = round(
                (constants["tashkent_rent_subsidy_bhm_uzs"] / rent_shared_local) * 100.0, 1
            )

        cities_out.append(item)

    tashkent = next(c for c in cities_out if c["id"] == "tashkent")
    tr_nat_cov = nat_out["turkiye"]["dorm_coverage_pct"]  # 24.6%
    esk_cov = next(c for c in cities_out if c["id"] == "eskisehir")["dorm_coverage_pct"]  # 26.0%

    policy_scenarios = [
        {
            "id": "baseline",
            "label": "Current Tashkent Baseline",
            "short_label": "Baseline\n(18.6% public)",
            **simulate_tashkent_policy(tashkent, constants, tashkent["dorm_coverage_pct"], 0, 160.0),
        },
        {
            "id": "kyk_national",
            "label": "Match Türkiye KYK National (24.6%)",
            "short_label": "KYK National\n(24.6% public)",
            **simulate_tashkent_policy(tashkent, constants, tr_nat_cov, 0, 160.0),
        },
        {
            "id": "hybrid_kyk_pbsa",
            "label": "KYK National + 15k PBSA Hybrid",
            "short_label": "KYK 24.6%\n+ 15k PBSA",
            **simulate_tashkent_policy(tashkent, constants, tr_nat_cov, 15000, 160.0),
        },
        {
            "id": "eskisehir_plus_pbsa",
            "label": "Eskişehir Ratio (26.0%) + 25k PBSA",
            "short_label": "Eskişehir 26%\n+ 25k PBSA",
            **simulate_tashkent_policy(tashkent, constants, esk_cov, 25000, 160.0),
        },
    ]

    return {
        "metadata": raw["metadata"],
        "national_benchmarks": nat_out,
        "cities": cities_out,
        "policy_scenarios": policy_scenarios,
        "sources_registry": raw["sources_registry"],
    }


def setup_matplotlib_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
            "axes.edgecolor": COLORS["grid"],
            "axes.linewidth": 0.8,
            "axes.facecolor": COLORS["canvas"],
            "figure.facecolor": COLORS["canvas"],
            "text.color": COLORS["ink"],
            "axes.labelcolor": COLORS["ink_muted"],
            "xtick.color": COLORS["ink_muted"],
            "ytick.color": COLORS["ink"],
            "grid.color": COLORS["grid"],
            "grid.linewidth": 0.6,
            "savefig.dpi": 300,
        }
    )


def build_chart_coverage(analysis: dict[str, Any]) -> None:
    cities = sorted(analysis["cities"], key=lambda x: x["dorm_coverage_pct"])
    tr_nat = analysis["national_benchmarks"]["turkiye"]["dorm_coverage_pct"]
    uz_nat = analysis["national_benchmarks"]["uzbekistan"]["dorm_coverage_pct"]

    labels = [f"{c['name']}\n({c['public_dorm_beds']:,} beds)" for c in cities]
    values = [c["dorm_coverage_pct"] for c in cities]
    bar_colors = [COLORS["ochre"] if c["is_focus"] else COLORS["petrol"] for c in cities]

    fig, ax = plt.subplots(figsize=(7.2, 3.35))
    y = np.arange(len(cities))
    bars = ax.barh(y, values, height=0.58, color=bar_colors, edgecolor="none", zorder=3)

    ax.axvline(tr_nat, color=COLORS["teal"], linestyle="--", linewidth=1.5, zorder=4)
    ax.text(
        tr_nat + 0.45,
        0.15,
        f"Türkiye KYK National\n{tr_nat:.1f}% (996.3k beds)",
        color=COLORS["teal"],
        fontsize=8.2,
        fontweight="bold",
        va="bottom",
    )

    ax.axvline(uz_nat, color=COLORS["slate"], linestyle=":", linewidth=1.3, zorder=4)
    ax.text(
        uz_nat - 0.45,
        0.15,
        f"Uzbekistan National\n{uz_nat:.1f}%",
        color=COLORS["slate"],
        fontsize=7.8,
        ha="right",
        va="bottom",
    )

    for bar, c in zip(bars, cities):
        w = bar.get_width()
        tag = " (Est.)" if "Estimate" in c["campus_students_status"] or "Range" in c["public_dorm_beds_status"] else ""
        ax.text(
            w + 0.45,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.1f}%{tag}",
            va="center",
            ha="left",
            fontsize=8.6,
            fontweight="bold" if c["is_focus"] else "semibold",
            color=COLORS["ochre"] if c["is_focus"] else COLORS["ink"],
            bbox=dict(facecolor=COLORS["canvas"], edgecolor="none", pad=1.2, alpha=0.92),
            zorder=5,
        )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.8)
    ax.set_xlim(0, 34.5)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.xaxis.grid(True, linestyle="-", alpha=0.65, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_xlabel("Public Dormitory Beds as % of Campus / Face-to-Face Students", fontsize=8.8, labelpad=6)
    ax.set_title(
        "Public Dormitory Coverage: Megacities Lag Mid-Sized Student Hubs",
        fontsize=10.8,
        fontweight="bold",
        loc="left",
        pad=10,
        color=COLORS["ink"],
    )

    fig.text(
        0.01,
        0.01,
        "Sources: YÖK (2025–26), GSB/KYK (2025–26), stat.uz & MHOSI (2025–26). Excludes open/distance learners (AÖF, AUZEF, sirtqi).",
        fontsize=7.0,
        color=COLORS["ink_muted"],
    )
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    fig.savefig(CHARTS_DIR / "chart1_coverage.png", dpi=300)
    plt.close(fig)


def build_chart_rent_burden(analysis: dict[str, Any]) -> None:
    cities = sorted(analysis["cities"], key=lambda x: x["rent_1br_to_wage_pct"])
    names = [c["name"] for c in cities]
    y = np.arange(len(cities))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=True)

    # Left panel: Monthly Rent in USD (1-room vs 2-person shared)
    rent_1br = [c["rent_1br_usd"] for c in cities]
    rent_shared = [c["rent_shared_usd"] for c in cities]
    c_main = [COLORS["ochre"] if c["is_focus"] else COLORS["petrol"] for c in cities]
    c_shared = [COLORS["ochre_soft"] if c["is_focus"] else COLORS["petrol_light"] for c in cities]

    h = 0.34
    b1 = ax1.barh(y + h / 2, rent_1br, height=h, color=c_main, label="1-Room / 1+1 Flat", zorder=3)
    b2 = ax1.barh(y - h / 2, rent_shared, height=h, color=c_shared, label="Shared Room (2-Way Split)", zorder=3)

    for bar, val, c in zip(b1, rent_1br, cities):
        ax1.text(
            val + 10,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.0f}",
            va="center",
            fontsize=8.0,
            fontweight="bold" if c["is_focus"] else "normal",
            color=COLORS["ochre"] if c["is_focus"] else COLORS["ink"],
            parse_math=False,
        )
    for bar, val in zip(b2, rent_shared):
        ax1.text(
            val + 10,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.0f}",
            va="center",
            fontsize=7.6,
            color=COLORS["ink_muted"],
            parse_math=False,
        )

    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=9.0, fontweight="semibold")
    ax1.set_xlim(0, 610)
    ax1.set_ylim(-0.6, 4.75)
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.xaxis.grid(True, alpha=0.65, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.set_xlabel("Monthly Rent (USD, Dec 2026 FX)", fontsize=8.3)
    ax1.set_title("A. Private Rent Levels (USD/mo)", fontsize=9.6, fontweight="bold", loc="left", pad=8)

    # Right panel: Rent-to-Entry-Wage Burden (%)
    burden_1br = [c["rent_1br_to_wage_pct"] for c in cities]
    burden_shared = [c["rent_shared_to_wage_pct"] for c in cities]

    r1 = ax2.barh(y + h / 2, burden_1br, height=h, color=c_main, zorder=3)
    r2 = ax2.barh(y - h / 2, burden_shared, height=h, color=c_shared, zorder=3)

    ax2.axvline(30.0, color=COLORS["teal"], linestyle="--", linewidth=1.25, zorder=4)
    ax2.text(
        31.8,
        4.48,
        "30% Stress Threshold",
        color=COLORS["teal"],
        fontsize=7.4,
        fontweight="bold",
        va="center",
        bbox=dict(facecolor=COLORS["canvas"], edgecolor="none", pad=1.0, alpha=0.9),
        zorder=5,
    )

    for bar, val, c in zip(r1, burden_1br, cities):
        ax2.text(
            val + 2.2,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.0f}%",
            va="center",
            fontsize=8.0,
            fontweight="bold" if c["is_focus"] else "normal",
            color=COLORS["ochre"] if c["is_focus"] else COLORS["ink"],
        )
    for bar, val in zip(r2, burden_shared):
        ax2.text(
            val + 2.2,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.0f}%",
            va="center",
            fontsize=7.6,
            color=COLORS["ink_muted"],
            bbox=dict(facecolor=COLORS["canvas"], edgecolor="none", pad=0.8, alpha=0.88),
            zorder=5,
        )

    ax2.set_xlim(0, 122)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.xaxis.grid(True, alpha=0.65, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_xlabel("% of Monthly Entry-Level Wage", fontsize=8.3)
    ax2.set_title("B. Share of Entry-Level Pay", fontsize=9.6, fontweight="bold", loc="left", pad=8)

    handles, leg_labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        leg_labels,
        frameon=False,
        fontsize=7.9,
        loc="lower center",
        bbox_to_anchor=(0.52, 0.055),
        ncol=2,
    )
    fig.text(
        0.01,
        0.01,
        "Sources: IMRI Tashkent (2026); Endeksa/BETAM × 55 m² (late 2026); Türkiye 2026 net min. wage ($549); Tashkent est. entry pay ($400).",
        fontsize=6.9,
        color=COLORS["ink_muted"],
        parse_math=False,
    )
    plt.tight_layout(rect=[0, 0.12, 1, 1])
    fig.savefig(CHARTS_DIR / "chart2_rent_burden.png", dpi=300)
    plt.close(fig)


def build_chart_simulator(analysis: dict[str, Any]) -> None:
    scenarios = analysis["policy_scenarios"]
    x = np.arange(len(scenarios))
    labels = [s["short_label"] for s in scenarios]

    pub = np.array([s["public_occupied"] / 1000.0 for s in scenarios])
    pbsa = np.array([s["pbsa_occupied"] / 1000.0 for s in scenarios])
    unmet = np.array([s["unmet_deficit"] / 1000.0 for s in scenarios])
    costs = [s["scenario_weighted_cost_usd"] for s in scenarios]

    fig, ax = plt.subplots(figsize=(7.2, 3.25))
    w = 0.52

    ax.bar(x, pub, width=w, color=COLORS["petrol"], label="Public / PPP Dorm Beds ($25/mo)", zorder=3)
    ax.bar(x, pbsa, width=w, bottom=pub, color=COLORS["teal"], label="Licensed Private PBSA ($115/mo)", zorder=3)
    ax.bar(
        x,
        unmet,
        width=w,
        bottom=pub + pbsa,
        color=COLORS["ochre_soft"],
        edgecolor=COLORS["ochre"],
        linewidth=0.7,
        label="Unmet Deficit → Private Rentals ($200/mo)",
        zorder=3,
    )

    for idx, s in enumerate(scenarios):
        # Annotate unmet bed deficit inside top segment if large enough
        if unmet[idx] >= 22:
            ax.text(
                x[idx],
                pub[idx] + pbsa[idx] + unmet[idx] / 2,
                f"{unmet[idx]:.1f}k\nunmet",
                ha="center",
                va="center",
                fontsize=7.6,
                fontweight="bold",
                color=COLORS["ink"],
            )
        elif unmet[idx] >= 12:
            ax.text(
                x[idx],
                pub[idx] + pbsa[idx] + unmet[idx] / 2,
                f"{unmet[idx]:.1f}k unmet",
                ha="center",
                va="center",
                fontsize=7.1,
                fontweight="bold",
                color=COLORS["ink"],
            )
        if pbsa[idx] >= 10:
            ax.text(
                x[idx],
                pub[idx] + pbsa[idx] / 2,
                f"{pbsa[idx]:.0f}k PBSA",
                ha="center",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color="#FFFFFF",
            )
        ax.text(
            x[idx],
            pub[idx] / 2,
            f"{pub[idx]:.1f}k",
            ha="center",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color="#FFFFFF",
        )
        # Callout above bar: weighted average cost & burden (1-decimal precision matches prose)
        ax.text(
            x[idx],
            (pub[idx] + pbsa[idx] + unmet[idx]) + 3.5,
            f"Avg: ${costs[idx]:.1f}/mo\n({s['scenario_burden_pct']:.1f}% wage)",
            ha="center",
            va="bottom",
            fontsize=7.6,
            fontweight="bold",
            color=COLORS["ochre"] if idx == 0 else COLORS["petrol"],
            parse_math=False,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylim(0, 146)
    ax.set_ylabel("Non-Family Full-Time Students (Thousands)", fontsize=8.4)
    ax.yaxis.grid(True, alpha=0.65, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title(
        "Tashkent Policy Scenarios: Closing the 62.7k Student Bed Deficit",
        fontsize=10.6,
        fontweight="bold",
        loc="left",
        pad=10,
    )
    ax.legend(frameon=False, fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)

    fig.text(
        0.01,
        0.005,
        "Model basis: 114,677 non-family full-time students in Tashkent (41% of 279,700 est. full-time). Fixed unit prices; compositional shift only.",
        fontsize=6.8,
        color=COLORS["ink_muted"],
    )
    plt.tight_layout(rect=[0, 0.09, 1, 1])
    fig.savefig(CHARTS_DIR / "chart3_tashkent_simulator.png", dpi=300)
    plt.close(fig)


def main() -> None:
    raw = json.loads((DATA_DIR / "housing_dataset.json").read_text(encoding="utf-8"))
    analysis = compute_analysis(raw)

    # Save computed JSON and JS mirror for zero-CORS file:// + GitHub Pages compatibility
    (DATA_DIR / "analysis_output.json").write_text(
        json.dumps(analysis, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (DATA_DIR / "dashboard_data.js").write_text(
        "// Auto-generated by scripts/analyze.py from data/housing_dataset.json\n"
        "window.HOUSING_ANALYSIS = "
        + json.dumps(analysis, indent=2, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )

    setup_matplotlib_style()
    build_chart_coverage(analysis)
    build_chart_rent_burden(analysis)
    build_chart_simulator(analysis)

    # Print verification summary
    print("=== NATIONAL BENCHMARKS ===")
    for k, b in analysis["national_benchmarks"].items():
        print(
            f"  {b['country']:10s} | campus={b['campus_students']:>9,} | beds={b['public_dorm_beds']:>7,} "
            f"| cov={b['dorm_coverage_pct']:>5.1f}% | dorm_usd=${b['dorm_fee_min_usd']:.0f}-${b['dorm_fee_max_usd']:.0f}"
        )

    print("\n=== CITY COMPARISON ===")
    print(f"  {'City':10s} | {'Campus':>9s} | {'Beds':>7s} | {'Cov%':>5s} | {'1BR USD':>7s} | {'Shr USD':>7s} | {'1BR/Wage':>8s} | {'Shr/Wage':>8s}")
    for c in analysis["cities"]:
        print(
            f"  {c['name']:10s} | {c['campus_students']:>9,} | {c['public_dorm_beds']:>7,} "
            f"| {c['dorm_coverage_pct']:>4.1f}% | ${c['rent_1br_usd']:>6.0f} | ${c['rent_shared_usd']:>6.0f} "
            f"| {c['rent_1br_to_wage_pct']:>7.1f}% | {c['rent_shared_to_wage_pct']:>7.1f}%"
        )

    print("\n=== TASHKENT POLICY SCENARIOS ===")
    for s in analysis["policy_scenarios"]:
        print(
            f"  {s['label']:36s} | new_pub={s['new_public_beds_required']:>6,} | pbsa={s['pbsa_occupied']:>6,} "
            f"| unmet={s['unmet_deficit']:>6,} (-{s['deficit_reduction_pct']:>4.1f}%) "
            f"| avg_cost=${s['scenario_weighted_cost_usd']:>5.1f} ({s['scenario_burden_pct']:>4.1f}% wage, -{s['burden_relief_pp']:.1f}pp)"
        )

    print("\nExported: data/analysis_output.json, data/dashboard_data.js, and 3 charts in charts/.")


if __name__ == "__main__":
    main()
