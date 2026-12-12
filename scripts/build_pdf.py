"""
Build the exact 2-page A4 policy & data brief PDF from verified analysis outputs:
  Tashkent_Turkiye_Student_Housing_Brief.pdf

Uses Matplotlib's bundled cross-platform DejaVu Unicode TTF fonts + subsetting
so raw text extraction stays 100% clean (zero U+FD3E/U+FD3F/U+2010/U+00A0/U+00AD
artifacts and exact copy-pasteable ASCII URLs) and total PDF size stays < 500 KB.

Usage:
  python scripts/build_pdf.py
  python scripts/build_pdf.py --live-url "https://rakhamir95.github.io/student-housing-kyk-explorer/"
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import matplotlib
import pymupdf as fitz
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "analysis_output.json"
ASSETS_DIR = ROOT / "assets"
CHARTS_DIR = ROOT / "charts"
OUTPUT_PDF = ROOT / "Tashkent_Turkiye_Student_Housing_Brief.pdf"

TTF_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
FONT_SERIF_R = str(TTF_DIR / "DejaVuSerif.ttf")
FONT_SERIF_B = str(TTF_DIR / "DejaVuSerif-Bold.ttf")
FONT_SANS_R = str(TTF_DIR / "DejaVuSans.ttf")
FONT_SANS_B = str(TTF_DIR / "DejaVuSans-Bold.ttf")
FONT_SANS_I = str(TTF_DIR / "DejaVuSans-Oblique.ttf")
FONT_MONO_R = str(TTF_DIR / "DejaVuSansMono.ttf")
FONT_MONO_B = str(TTF_DIR / "DejaVuSansMono-Bold.ttf")

# Cohesive palette (RGB 0..1)
C_INK = (18 / 255, 29 / 255, 38 / 255)          # #121D26
C_MUTED = (61 / 255, 77 / 255, 91 / 255)        # #3D4D5B
C_SOFT = (96 / 255, 114 / 255, 130 / 255)       # #607282
C_PETROL = (21 / 255, 69 / 255, 99 / 255)       # #154563
C_OCHRE = (160 / 255, 68 / 255, 14 / 255)       # #A0440E
C_TEAL = (15 / 255, 101 / 255, 98 / 255)        # #0F6562
C_RULE = (206 / 255, 218 / 255, 227 / 255)      # #CEDAE3
C_PANEL = (244 / 255, 247 / 255, 249 / 255)     # #F4F7F9
C_OCHRE_BG = (248 / 255, 236 / 255, 227 / 255)  # #F8ECE3

PAGE_W = 595.28
PAGE_H = 841.89
M_X = 36.0
CONTENT_W = PAGE_W - 2 * M_X


def register_fonts(page: fitz.Page) -> None:
    page.insert_font(fontname="SerifB", fontfile=FONT_SERIF_B)
    page.insert_font(fontname="SansR", fontfile=FONT_SANS_R)
    page.insert_font(fontname="SansB", fontfile=FONT_SANS_B)
    page.insert_font(fontname="SansI", fontfile=FONT_SANS_I)
    page.insert_font(fontname="MonoR", fontfile=FONT_MONO_R)
    page.insert_font(fontname="MonoB", fontfile=FONT_MONO_B)


def draw_rule(page: fitz.Page, y: float, color=C_RULE, width: float = 0.75) -> None:
    page.draw_line(fitz.Point(M_X, y), fitz.Point(PAGE_W - M_X, y), color=color, width=width)


def safe_textbox(page: fitz.Page, rect: fitz.Rect, text: str, **kwargs) -> float:
    rc = page.insert_textbox(rect, text, **kwargs)
    if rc < 0:
        raise RuntimeError(f"PDF textbox overflow ({rc:.1f}pt) for text: {text[:65]!r}")
    return rc


def optimize_chart_png(path: Path, max_width: int = 1350) -> bytes:
    """Losslessly quantize crisp flat-color Matplotlib charts to compact palette PNG."""
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        if rgb.width > max_width:
            new_h = int(round(rgb.height * (max_width / rgb.width)))
            rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
        pal = rgb.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        buf = io.BytesIO()
        pal.save(buf, format="PNG", optimize=True)
        return buf.getvalue()


def optimize_banner_jpeg(path: Path, target_ratio: float, max_width: int = 1120) -> bytes:
    """Crop architectural band cleanly and encode as high-quality JPEG for compact PDF size."""
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        w_img, h_img = rgb.size
        crop_top = int(round(h_img * 0.34))
        cropped = rgb.crop((0, crop_top, w_img, h_img))
        cw, ch = cropped.size
        if cw / ch > target_ratio:
            new_w = int(round(ch * target_ratio))
            x0_c = (cw - new_w) // 2
            cropped = cropped.crop((x0_c, 0, x0_c + new_w, ch))
        else:
            new_h = int(round(cw / target_ratio))
            y0_c = max(0, ch - new_h)
            cropped = cropped.crop((0, y0_c, cw, ch))
        if cropped.width > max_width:
            new_h = int(round(cropped.height * (max_width / cropped.width)))
            cropped = cropped.resize((max_width, new_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        cropped.save(buf, format="JPEG", quality=82, optimize=True)
        return buf.getvalue()


def build_pdf(live_url: str) -> None:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    tr = data["national_benchmarks"]["turkiye"]
    uz = data["national_benchmarks"]["uzbekistan"]
    cities = {c["id"]: c for c in data["cities"]}
    tsh = cities["tashkent"]
    esk = cities["eskisehir"]
    scenarios = {s["id"]: s for s in data["policy_scenarios"]}

    doc = fitz.open()

    # =========================================================================
    # PAGE 1: MASTHEAD, EXECUTIVE SUMMARY, KPI STRIP, CHART 1 & CHART 2
    # =========================================================================
    p1 = doc.new_page(width=PAGE_W, height=PAGE_H)
    register_fonts(p1)

    p1.draw_rect(fitz.Rect(0, 0, PAGE_W, 5), color=None, fill=C_PETROL)

    y = 21.0
    p1.insert_text(
        fitz.Point(M_X, y + 8),
        "POLICY & DATA BRIEF  ·  HIGHER EDUCATION & URBAN ECONOMICS",
        fontname="MonoB",
        fontsize=7.2,
        color=C_OCHRE,
    )
    safe_textbox(
        p1,
        fitz.Rect(PAGE_W - M_X - 180, y, PAGE_W - M_X, y + 14),
        "December 2026  |  Page 1 of 2",
        fontname="MonoR",
        fontsize=7.2,
        color=C_SOFT,
        align=fitz.TEXT_ALIGN_RIGHT,
    )

    y += 15.0
    safe_textbox(
        p1,
        fitz.Rect(M_X, y, PAGE_W - M_X, y + 48),
        "Student Housing & KYK Policy Explorer:\nTashkent vs. Turkish University Cities",
        fontname="SerifB",
        fontsize=14.6,
        color=C_INK,
        lineheight=1.18,
    )

    y += 42.0
    author_line = (
        "Author: Amirbek Raxmatillayev (Tashkent, Uzbekistan) · "
        "FX basis: 12,148 UZS/USD, 51.15 TRY/USD (Dec 2026)"
    )
    p1.insert_text(fitz.Point(M_X, y + 8), author_line, fontname="SansR", fontsize=7.3, color=C_MUTED)

    y += 13.0
    links_box = fitz.Rect(M_X, y, PAGE_W - M_X, y + 17)
    p1.draw_rect(links_box, color=C_RULE, fill=C_PANEL, width=0.6)

    p1.insert_text(fitz.Point(M_X + 7, y + 11.2), "Interactive explorer:", fontname="SansB", fontsize=6.9, color=C_INK)
    r_live = fitz.Rect(M_X + 94, y + 2.5, M_X + 356, y + 14.5)
    p1.insert_text(fitz.Point(r_live.x0, y + 11.2), live_url, fontname="MonoR", fontsize=6.7, color=C_TEAL)
    if live_url.startswith("http") and "<" not in live_url:
        p1.insert_link({"kind": fitz.LINK_URI, "from": r_live, "uri": live_url})

    repo_url = "https://github.com/rakhamir95/student-housing-kyk-explorer"
    r_repo = fitz.Rect(M_X + 362, y + 2.5, PAGE_W - M_X - 6, y + 14.5)
    safe_textbox(
        p1,
        r_repo,
        "Code & Data (GitHub)",
        fontname="SansB",
        fontsize=6.8,
        color=C_PETROL,
        align=fitz.TEXT_ALIGN_RIGHT,
    )
    p1.insert_link({"kind": fitz.LINK_URI, "from": r_repo, "uri": repo_url})

    y += 22.0
    banner_h = 102.0
    banner_rect = fitz.Rect(M_X, y, PAGE_W - M_X, y + banner_h)
    banner_bytes = optimize_banner_jpeg(ASSETS_DIR / "hero_banner.png", banner_rect.width / banner_rect.height)
    p1.insert_image(banner_rect, stream=banner_bytes, keep_proportion=False)
    p1.draw_rect(banner_rect, color=C_RULE, width=0.6)

    y += banner_h + 10.0
    p1.insert_text(fitz.Point(M_X, y + 8), "Executive Summary", fontname="SerifB", fontsize=10.2, color=C_INK)
    y += 12.0
    exec_text = (
        f"Uzbekistan's university enrollment reached {uz['total_enrolled_students']:,} in 2025-2026 across 215 institutions, "
        f"with {tsh['total_enrolled_students']:,} students (37.7%) in Tashkent's 98 universities. Even after state and PPP "
        f"construction expanded Tashkent to roughly {tsh['public_dorm_beds']:,} dormitory beds, an estimated "
        f"{tsh['unmet_bed_deficit_est']:,} non-family full-time students still rent privately where a median 1-room flat "
        f"costs ${tsh['rent_1br_usd']:.0f}/month (100% of an estimated $400 entry graduate pay). Benchmarking Tashkent "
        f"against Istanbul, Ankara, Izmir, and Eskişehir shows what Türkiye's KYK system solves and where private PBSA "
        f"is required. Nationally, KYK covers {tr['dorm_coverage_pct']:.1f}% of face-to-face students "
        f"({tr['public_dorm_beds']:,} beds) at ${tr['dorm_fee_min_usd']:.0f}-${tr['dorm_fee_max_usd']:.0f}/month in the "
        f"2025-2026 tariff (~$19-$31 in 2026-2027) plus a ${tr['meal_subsidy_monthly_usd']:.0f}/month meal credit, yet "
        f"megacity Istanbul drops to 4.9% while mid-sized Eskişehir reaches 26.0% alongside $241 1+1 rents. Pairing "
        f"Türkiye's 24.6% public ratio (+16,806 beds) with 15,000 licensed PBSA beds cuts Tashkent's unmet deficit by 50.7%."
    )
    safe_textbox(
        p1,
        fitz.Rect(M_X, y, PAGE_W - M_X, y + 100),
        exec_text,
        fontname="SansR",
        fontsize=7.65,
        color=C_INK,
        lineheight=1.32,
    )

    y += 98.0
    draw_rule(p1, y, color=C_INK, width=1.1)
    kpi_h = 54.0
    kpis = [
        ("Türkiye KYK National", f"{tr['dorm_coverage_pct']:.1f}%", f"{tr['public_dorm_beds']:,} beds / 4.05M campus", C_TEAL),
        ("Tashkent Dorm Coverage", f"{tsh['dorm_coverage_pct']:.1f}%", "~52k beds / ~279.7k full-time (Est.)", C_OCHRE),
        ("Tashkent 1-Room / Wage", f"{tsh['rent_1br_to_wage_pct']:.0f}%", f"$400 vs. $400 pay (Eskişehir {esk['rent_1br_to_wage_pct']:.0f}%)", C_OCHRE),
        ("KYK Fee + Meal Credit", f"${tr['dorm_fee_min_usd']:.0f}-${tr['dorm_fee_max_usd']:.0f}", f"25-26 (26-27 <=$31) + ${tr['meal_subsidy_monthly_usd']:.0f} meal", C_PETROL),
    ]
    col_w = CONTENT_W / 4.0
    for i, (lbl, val, sub, col) in enumerate(kpis):
        x0 = M_X + i * col_w
        if i > 0:
            p1.draw_line(fitz.Point(x0, y + 4), fitz.Point(x0, y + kpi_h - 4), color=C_RULE, width=0.6)
        pad_x = 0 if i == 0 else 7
        p1.insert_text(fitz.Point(x0 + pad_x, y + 12), lbl, fontname="SansB", fontsize=6.9, color=C_MUTED)
        p1.insert_text(fitz.Point(x0 + pad_x, y + 29), val, fontname="MonoB", fontsize=13.0, color=col)
        safe_textbox(
            p1,
            fitz.Rect(x0 + pad_x, y + 32, x0 + col_w - 4, y + kpi_h),
            sub,
            fontname="SansR",
            fontsize=6.25,
            color=C_SOFT,
            lineheight=1.20,
        )
    draw_rule(p1, y + kpi_h, color=C_RULE, width=0.75)

    y += kpi_h + 10.0
    c1_h = 195.0
    p1.insert_image(
        fitz.Rect(M_X, y, PAGE_W - M_X, y + c1_h),
        stream=optimize_chart_png(CHARTS_DIR / "chart1_coverage.png"),
        keep_proportion=True,
    )

    y += c1_h + 6.0
    c2_h = 204.0
    p1.insert_image(
        fitz.Rect(M_X, y, PAGE_W - M_X, y + c2_h),
        stream=optimize_chart_png(CHARTS_DIR / "chart2_rent_burden.png"),
        keep_proportion=True,
    )

    draw_rule(p1, PAGE_H - 28, color=C_RULE, width=0.6)
    p1.insert_text(
        fitz.Point(M_X, PAGE_H - 16),
        "Amirbek Raxmatillayev · Student Housing & KYK Policy Explorer (Tashkent vs. Turkish University Cities)",
        fontname="SansR",
        fontsize=6.8,
        color=C_SOFT,
    )
    safe_textbox(
        p1,
        fitz.Rect(PAGE_W - M_X - 160, PAGE_H - 23, PAGE_W - M_X, PAGE_H - 10),
        "Verified 2025-2026 Public Data",
        fontname="MonoR",
        fontsize=6.8,
        color=C_SOFT,
        align=fitz.TEXT_ALIGN_RIGHT,
    )

    # =========================================================================
    # PAGE 2: POLICY SIMULATOR, 5-CITY TABLE, TAKEAWAYS, DIRECT SOURCES
    # =========================================================================
    p2 = doc.new_page(width=PAGE_W, height=PAGE_H)
    register_fonts(p2)
    p2.draw_rect(fitz.Rect(0, 0, PAGE_W, 5), color=None, fill=C_PETROL)

    y = 20.0
    p2.insert_text(
        fitz.Point(M_X, y + 8),
        "STUDENT HOUSING & KYK POLICY EXPLORER · SCENARIO MODELING & RECOMMENDATIONS",
        fontname="MonoB",
        fontsize=7.0,
        color=C_PETROL,
    )
    safe_textbox(
        p2,
        fitz.Rect(PAGE_W - M_X - 150, y, PAGE_W - M_X, y + 14),
        "December 2026  |  Page 2 of 2",
        fontname="MonoR",
        fontsize=7.0,
        color=C_SOFT,
        align=fitz.TEXT_ALIGN_RIGHT,
    )
    draw_rule(p2, y + 14, color=C_RULE, width=0.6)

    y += 22.0
    p2.insert_text(fitz.Point(M_X, y + 9), "1. Modeling KYK & Private PBSA Scaling in Tashkent", fontname="SerifB", fontsize=10.4, color=C_INK)
    y += 14.0

    hyb = scenarios["hybrid_kyk_pbsa"]
    kyk = scenarios["kyk_national"]
    esk_s = scenarios["eskisehir_plus_pbsa"]
    sim_intro = (
        f"Applying Uzbekistan's national 41% non-family housing share (Gazeta.uz / Legislative Chamber, 2026) to Tashkent's "
        f"estimated {tsh['campus_students']:,} full-time students yields {hyb['non_family_need_students']:,} students needing "
        f"non-family beds, leaving {hyb['baseline_unmet_deficit']:,} outside current university dorms (~52,000 beds). "
        f"Matching Türkiye's {tr['dorm_coverage_pct']:.1f}% KYK ratio requires {kyk['new_public_beds_required']:,} new public "
        f"beds (closely matching Uzbekistan's 17,000-bed EBRD/PPP pipeline for Tashkent). Pairing that expansion with "
        f"15,000 licensed PBSA beds ($115/mo) cuts the private-rental deficit by {hyb['deficit_reduction_pct']:.1f}% to "
        f"{hyb['unmet_deficit']:,} and lowers average cohort housing cost from ${hyb['baseline_weighted_cost_usd']:.1f} to "
        f"${hyb['scenario_weighted_cost_usd']:.1f}/mo (-{hyb['burden_relief_pp']:.1f} pp of entry pay). Reaching Eskişehir's "
        f"26.0% public ratio plus 25,000 PBSA beds cuts unmet need by {esk_s['deficit_reduction_pct']:.1f}%."
    )
    safe_textbox(
        p2,
        fitz.Rect(M_X, y, PAGE_W - M_X, y + 70),
        sim_intro,
        fontname="SansR",
        fontsize=7.55,
        color=C_INK,
        lineheight=1.32,
    )

    y += 69.0
    c3_h = 200.0
    p2.insert_image(
        fitz.Rect(M_X, y, PAGE_W - M_X, y + c3_h),
        stream=optimize_chart_png(CHARTS_DIR / "chart3_tashkent_simulator.png"),
        keep_proportion=True,
    )

    y += c3_h + 10.0
    p2.insert_text(fitz.Point(M_X, y + 8), "2. Five-City Comparative Dataset (2025-2026 Verified Figures & Labeled Estimates)", fontname="SerifB", fontsize=9.8, color=C_INK)
    y += 13.5

    col_specs = [
        ("City", 78, fitz.TEXT_ALIGN_LEFT),
        ("Campus Stud.", 66, fitz.TEXT_ALIGN_RIGHT),
        ("Dorm Beds", 60, fitz.TEXT_ALIGN_RIGHT),
        ("Coverage", 47, fitz.TEXT_ALIGN_RIGHT),
        ("1-Rm (USD)", 53, fitz.TEXT_ALIGN_RIGHT),
        ("Shared", 44, fitz.TEXT_ALIGN_RIGHT),
        ("Entry Pay", 50, fitz.TEXT_ALIGN_RIGHT),
        ("1-Rm/Wage", 51, fitz.TEXT_ALIGN_RIGHT),
        ("Dorm Fee/Mo", 74, fitz.TEXT_ALIGN_RIGHT),
    ]
    row_h = 15.5
    p2.draw_rect(fitz.Rect(M_X, y, PAGE_W - M_X, y + row_h), color=None, fill=C_PANEL)
    draw_rule(p2, y, color=C_INK, width=0.9)
    draw_rule(p2, y + row_h, color=C_RULE, width=0.7)

    cx = M_X
    for title, w, align in col_specs:
        safe_textbox(
            p2,
            fitz.Rect(cx + 2, y + 3.2, cx + w - 2, y + row_h),
            title,
            fontname="SansB",
            fontsize=6.6,
            color=C_MUTED,
            align=align,
        )
        cx += w
    y += row_h

    for c in data["cities"]:
        if c["is_focus"]:
            p2.draw_rect(fitz.Rect(M_X, y, PAGE_W - M_X, y + row_h), color=None, fill=C_OCHRE_BG)
        campus_s = f"{c['campus_students']:,}" + ("*" if c["campus_students_status"] != "Official" else "")
        beds_s = f"{c['public_dorm_beds']:,}" + ("*" if c["public_dorm_beds_status"] != "Official" else "")
        rent_s = f"${c['rent_1br_usd']:.0f}" + ("*" if "Derived" in c["rent_1br_status"] else "")
        fee_s = "~$25 (300k UZS)" if c["id"] == "tashkent" else f"${c['dorm_fee_min_usd']:.0f}-${c['dorm_fee_max_usd']:.0f}+meal"
        vals = [
            "Tashkent (UZB)" if c["id"] == "tashkent" else f"{c['name']} (TÜR)",
            campus_s,
            beds_s,
            f"{c['dorm_coverage_pct']:.1f}%",
            rent_s,
            f"${c['rent_shared_usd']:.0f}",
            f"${c['entry_wage_usd']:.0f}",
            f"{c['rent_1br_to_wage_pct']:.1f}%",
            fee_s,
        ]
        cx = M_X
        for idx, ((_, w, align), val) in enumerate(zip(col_specs, vals)):
            fn = ("SansB" if c["is_focus"] else "SansR") if idx == 0 else ("MonoB" if c["is_focus"] else "MonoR")
            col = C_OCHRE if c["is_focus"] and idx in (0, 3, 7) else C_INK
            safe_textbox(
                p2,
                fitz.Rect(cx + 2, y + 3.2, cx + w - 2, y + row_h),
                val,
                fontname=fn,
                fontsize=6.55 if idx > 0 else 6.8,
                color=col,
                align=align,
            )
            cx += w
        draw_rule(p2, y + row_h, color=C_RULE, width=0.5)
        y += row_h

    p2.insert_text(
        fitz.Point(M_X, y + 8),
        "*Derived estimate or reported range (see Sources). Turkish 1+1 = Endeksa/BETAM TRY/m² x 55 m². KYK 2026-27 tariff raised to ~$19-$31.",
        fontname="SansI",
        fontsize=6.2,
        color=C_SOFT,
    )

    y += 17.0
    p2.insert_text(fitz.Point(M_X, y + 8), "3. Three KYK Policy Takeaways for Uzbekistan", fontname="SerifB", fontsize=9.8, color=C_INK)
    y += 13.5

    takeaways = [
        (
            "Pair Public Dorms with PBSA",
            "Istanbul's 4.9% KYK coverage shows megacity land costs constrain public dorms alone. Scaling private supply in Tashkent requires 10-15 year university occupancy contracts, New Tashkent campus plots, and strict pre-occupancy licensing (preventing evictions like the Oct 2026 TSTU PPP case).",
        ),
        (
            "Link Support to Living Costs",
            "KYK combines low-cost beds ($15-$24 in 25-26; ~$19-$31 in 26-27) with a 245 TRY/day (~$144/mo) meal credit. Tashkent's 1 BHM ($36/mo) rent voucher covers just 9.1% of a 1-room flat and misses informal leases. Indexing vouchers to IMRI data and simplifying ijara.soliq.uz registration boosts relief.",
        ),
        (
            "De-concentrate Campuses",
            "Tashkent holds 45.6% of Uzbekistan's universities. Eskişehir (26.0% KYK coverage, $241 1+1 rent) proves secondary student hubs lower housing inflation. Expanding regional university campuses and faculty capacity eases both urban rent pressure and overcrowded lecture halls.",
        ),
    ]
    card_gap = 9.0
    card_w = (CONTENT_W - 2 * card_gap) / 3.0
    card_h = 104.0
    for i, (title, body) in enumerate(takeaways):
        cx = M_X + i * (card_w + card_gap)
        box = fitz.Rect(cx, y, cx + card_w, y + card_h)
        p2.draw_rect(box, color=C_RULE, fill=C_PANEL, width=0.6)
        p2.draw_line(fitz.Point(cx, y), fitz.Point(cx + card_w, y), color=C_PETROL if i != 1 else C_TEAL, width=1.8)
        safe_textbox(
            p2,
            fitz.Rect(cx + 6, y + 6, cx + card_w - 6, y + 20),
            title,
            fontname="SansB",
            fontsize=7.3,
            color=C_INK,
            lineheight=1.15,
        )
        safe_textbox(
            p2,
            fitz.Rect(cx + 6, y + 20, cx + card_w - 6, y + card_h - 4),
            body,
            fontname="SansR",
            fontsize=6.55,
            color=C_MUTED,
            lineheight=1.28,
        )

    y += card_h + 11.0
    p2.insert_text(fitz.Point(M_X, y + 8), "4. Verified Direct Sources & Methodological Provenance", fontname="SerifB", fontsize=9.8, color=C_INK)
    y += 13.5

    source_items = [
        ("UzNews / stat.uz (2025-26)", "1.535M UZB students, 215 HEIs, 98 in Tashkent", "https://www.uznews.uz/ru/news/110587"),
        ("MHOSI Official News (gov.uz, 2026)", "394 dorms, 160,985 national beds, 58% need coverage", "https://gov.uz/en/edu/news/view/209317"),
        ("Gazeta.uz Housing & TSTU Reports (2026)", "741.5k full-time, 41% non-family, 152k renters", "https://www.gazeta.uz/ru/2026/08/20/students-uzb/"),
        ("Realting.uz / IMRI Tashkent Rent (2026)", "Median 1-room apartment rent: $400/month (+14% YoY)", "https://realting.uz/news/one-bedroom-or-two-bedroom-apartment-tashkent"),
        ("Presidential Decree UP-115 (Lex.uz, 2026)", "1.36M UZS MROT & 440k UZS BHM (Sep 1, 2026); CBU FX", "https://www.lex.uz/uz/docs/8283680"),
        ("YÖK Higher Education Portal (2025-26)", "4.05M formal campus students (excl. AÖF/AUZEF)", "https://istatistik.yok.gov.tr/"),
        ("GoFor GSB 2027 Budget Note PDF (Nov 2026)", "996,306 KYK beds nationwide (GSB ~1M in 2026-27)", "https://go-for.org/wp-content/uploads/2026/11/Genclik-ve-Spor-Bakanligi-2027-Butcesi-Hakkinda-Bilgi-Notu.pdf"),
        ("Hürriyet & Milli Gazete KYK Tariffs (2026)", "750-1,250 TRY (25-26), <=1,590 (26-27) + 245 TRY/d meals", "https://www.hurriyet.com.tr/egitim/yeni-kyk-ucretleri-belli-oldu-aylik-ucret-1-590-tlye-yukseldi-43292083"),
        ("BETAM & Endeksa Rent Indices (Late 2026)", "City TRY/m² (Ist 466, Izm 330, Ank 294, Esk 224) x 55m²", "https://betam.bahcesehir.edu.tr/kategori/ekonomik-arastirmalar/yayinlar/kiralik-konut-piyasasi-gorunumu/"),
        ("PwC Türkiye 2026 Minimum Wage Bulletin", "Net Asgari Ücret: 28,075.50 TRY/mo ($549 at 51.15 FX)", "https://www.pwc.com.tr/tr/hizmetlerimiz/insan-yonetimi-ve-organizasyon-danismanligi/sosyal-guvenlik-hizmetleri/bultenler/2025/2026-yili-asgari-ucreti-ve-asgari-ucret-destegi-hk.html"),
    ]

    col2_gap = 12.0
    col2_w = (CONTENT_W - col2_gap) / 2.0
    item_h = 23.0
    for idx, (sname, sdesc, surl) in enumerate(source_items):
        col_i = idx // 5
        row_i = idx % 5
        sx = M_X + col_i * (col2_w + col2_gap)
        sy = y + row_i * item_h
        p2.insert_text(fitz.Point(sx, sy + 7.5), sname, fontname="SansB", fontsize=6.55, color=C_PETROL)
        p2.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(sx, sy, sx + col2_w, sy + 10.5), "uri": surl})
        p2.insert_text(fitz.Point(sx, sy + 16.0), sdesc, fontname="SansR", fontsize=6.15, color=C_MUTED)
        p2.draw_line(fitz.Point(sx, sy + item_h - 2.5), fitz.Point(sx + col2_w, sy + item_h - 2.5), color=C_RULE, width=0.4)

    foot_y = PAGE_H - 52.0
    p2.draw_rect(fitz.Rect(M_X, foot_y, PAGE_W - M_X, foot_y + 22), color=C_RULE, fill=C_PANEL, width=0.6)
    p2.insert_text(
        fitz.Point(M_X + 7, foot_y + 9.5),
        "Reproducible Code, Full Source Registry & Live Interactive Simulator:",
        fontname="SansB",
        fontsize=6.85,
        color=C_INK,
    )
    r_foot_url = fitz.Rect(M_X + 7, foot_y + 11, PAGE_W - M_X - 7, foot_y + 21)
    p2.insert_text(fitz.Point(M_X + 7, foot_y + 19), live_url, fontname="MonoR", fontsize=6.8, color=C_TEAL)
    if live_url.startswith("http") and "<" not in live_url:
        p2.insert_link({"kind": fitz.LINK_URI, "from": r_foot_url, "uri": live_url})

    draw_rule(p2, PAGE_H - 25, color=C_RULE, width=0.6)
    p2.insert_text(
        fitz.Point(M_X, PAGE_H - 14),
        "Amirbek Raxmatillayev · Student Housing & KYK Policy Explorer · Tashkent, December 2026",
        fontname="SansR",
        fontsize=6.5,
        color=C_SOFT,
    )

    # Subset embedded TTF fonts to drastically cut file size while keeping clean ToUnicode mapping
    doc.subset_fonts()
    doc.save(OUTPUT_PDF, garbage=4, deflate=True, clean=True)
    size_kb = OUTPUT_PDF.stat().st_size / 1024.0
    print(f"Saved exact {len(doc)}-page A4 PDF -> {OUTPUT_PDF} ({size_kb:.1f} KB)")
    doc.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 2-page A4 student housing policy brief PDF.")
    parser.add_argument(
        "--live-url",
        default="https://rakhamir95.github.io/student-housing-kyk-explorer/",
        help="Live GitHub Pages URL to embed in the PDF.",
    )
    args = parser.parse_args()
    build_pdf(args.live_url)


if __name__ == "__main__":
    main()
