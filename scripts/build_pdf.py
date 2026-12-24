"""
Build the exact 2-page A4 policy & data brief PDF matching the web report:
  Tashkent_Turkiye_Student_Housing_Brief.pdf

Renders a semantic HTML + inline vector SVG A4 print layout with Switzer
typography, untinted neutrals, petrol/teal/ochre data accents, and clickable
source links via headless Chrome or Edge.

Usage:
  python scripts/build_pdf.py
  python scripts/build_pdf.py --live-url "https://rakhamir95.github.io/student-housing-kyk-explorer/"
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "analysis_output.json"
ASSETS_DIR = ROOT / "assets"
OUTPUT_PDF = ROOT / "Tashkent_Turkiye_Student_Housing_Brief.pdf"

REPO_URL = "https://github.com/rakhamir95/student-housing-kyk-explorer"

COLORS = {
    "ink": "#171717",
    "ink2": "#525252",
    "ink3": "#737373",
    "petrol": "#164e63",
    "petrol_soft": "#5b8fa6",
    "teal": "#0f6b67",
    "ochre": "#b85314",
    "ochre_soft": "#e6ab7c",
    "grid": "rgba(0,0,0,0.08)",
    "paper_tint": "#f7f7f6",
}


def img_data_uri(path: Path, max_width: int = 0, as_jpeg: bool = False) -> str:
    if as_jpeg:
        with Image.open(path) as im:
            rgb = im.convert("RGB")
            if max_width and rgb.width > max_width:
                nh = int(round(rgb.height * (max_width / rgb.width)))
                rgb = rgb.resize((max_width, nh), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=86, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def find_browser() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chrome") or "",
        shutil.which("msedge") or "",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise RuntimeError("No Chrome/Chromium/Edge binary found for vector PDF export.")


def svg_coverage(analysis: dict[str, Any]) -> str:
    cities = sorted(analysis["cities"], key=lambda x: x["dorm_coverage_pct"], reverse=True)
    tr_nat = analysis["national_benchmarks"]["turkiye"]["dorm_coverage_pct"]
    uz_nat = analysis["national_benchmarks"]["uzbekistan"]["dorm_coverage_pct"]

    W, H = 700, 174
    pad_l, pad_r, pad_t, pad_b = 112, 56, 22, 22
    plot_w = W - pad_l - pad_r
    row_h = (H - pad_t - pad_b) / len(cities)
    max_v = 35.0
    sx = lambda v: pad_l + (min(v, max_v) / max_v) * plot_w

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block">']
    for tick in (0, 7, 14, 21, 28, 35):
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{pad_t-3}" x2="{x:.1f}" y2="{H-pad_b}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-6}" text-anchor="middle" font-size="9.5" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">{tick}%</text>')

    # Benchmark dashed lines
    x_uz, x_tr = sx(uz_nat), sx(tr_nat)
    parts.append(f'<line x1="{x_uz:.1f}" y1="{pad_t-3}" x2="{x_uz:.1f}" y2="{H-pad_b}" stroke="{COLORS["ink3"]}" stroke-width="1.15" stroke-dasharray="3.5 3"/>')
    parts.append(f'<text x="{x_uz-4:.1f}" y="{pad_t-7}" text-anchor="end" font-size="9" font-weight="500" fill="{COLORS["ink2"]}">UZ {uz_nat:.1f}%</text>')
    parts.append(f'<line x1="{x_tr:.1f}" y1="{pad_t-3}" x2="{x_tr:.1f}" y2="{H-pad_b}" stroke="{COLORS["teal"]}" stroke-width="1.25" stroke-dasharray="3.5 3"/>')
    parts.append(f'<text x="{x_tr+4:.1f}" y="{pad_t-7}" text-anchor="start" font-size="9" font-weight="600" fill="{COLORS["teal"]}">KYK {tr_nat:.1f}%</text>')

    for i, c in enumerate(cities):
        yc = pad_t + i * row_h + row_h / 2
        val = c["dorm_coverage_pct"]
        bw = max(4.0, sx(val) - pad_l)
        col = COLORS["ochre"] if c["is_focus"] else COLORS["petrol"]
        est = "*" if c["campus_students_status"] != "Official" or c["public_dorm_beds_status"] != "Official" else ""
        parts.append(f'<text x="{pad_l-10}" y="{yc+0.5:.1f}" text-anchor="end" font-size="10.2" font-weight="{"600" if c["is_focus"] else "500"}" fill="{COLORS["ochre"] if c["is_focus"] else COLORS["ink"]}">{html.escape(c["name"])}</text>')
        parts.append(f'<text x="{pad_l-10}" y="{yc+10.5:.1f}" text-anchor="end" font-size="8.0" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">{c["public_dorm_beds"]:,} beds</text>')
        parts.append(f'<rect x="{pad_l}" y="{yc-7.5:.1f}" width="{bw:.1f}" height="15" rx="3.5" fill="{col}"/>')
        parts.append(f'<text x="{pad_l+bw+7:.1f}" y="{yc+3.5:.1f}" font-size="9.8" font-weight="600" fill="{COLORS["ochre"] if c["is_focus"] else COLORS["ink"]}" font-variant-numeric="tabular-nums" style="paint-order:stroke;stroke:#f7f7f6;stroke-width:3.5px;stroke-linejoin:round">{val:.1f}%{est}</text>')

    parts.append("</svg>")
    return "".join(parts)


def svg_rent_and_burden(analysis: dict[str, Any]) -> str:
    cities = sorted(analysis["cities"], key=lambda x: x["rent_1br_to_wage_pct"], reverse=True)
    W, H = 700, 192
    pad_t, pad_b = 28, 22
    row_h = (H - pad_t - pad_b) / len(cities)

    # Panel A: USD rent
    a_l, a_r = 76, 336
    a_w = a_r - a_l
    max_r = 580.0
    sa = lambda v: a_l + (min(v, max_r) / max_r) * a_w

    # Panel B: % of entry pay
    b_l, b_r = 392, 666
    b_w = b_r - b_l
    max_p = 115.0
    sb = lambda v: b_l + (min(v, max_p) / max_p) * b_w

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block">']
    parts.append(f'<text x="{a_l}" y="10" font-size="9.4" font-weight="600" fill="{COLORS["ink"]}">A. Private monthly rent (USD)</text>')
    parts.append(f'<text x="{b_l}" y="10" font-size="9.4" font-weight="600" fill="{COLORS["ink"]}">B. Share of entry-level monthly pay</text>')

    for tick in (0, 150, 300, 450):
        x = sa(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{H-pad_b}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-6}" text-anchor="middle" font-size="8.8" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">${tick}</text>')

    for tick in (0, 25, 50, 75, 100):
        x = sb(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{H-pad_b}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-6}" text-anchor="middle" font-size="8.8" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">{tick}%</text>')

    # 30% housing stress line — label sits cleanly ABOVE the plot area
    xs = sb(30)
    parts.append(f'<line x1="{xs:.1f}" y1="{pad_t}" x2="{xs:.1f}" y2="{H-pad_b}" stroke="{COLORS["teal"]}" stroke-width="1.2" stroke-dasharray="3.5 3"/>')
    parts.append(f'<text x="{xs+3:.1f}" y="{pad_t-5}" font-size="8.0" font-weight="600" fill="{COLORS["teal"]}">30% stress line</text>')

    for i, c in enumerate(cities):
        y = pad_t + i * row_h
        col1 = COLORS["ochre"] if c["is_focus"] else COLORS["petrol"]
        col2 = COLORS["ochre_soft"] if c["is_focus"] else COLORS["petrol_soft"]
        parts.append(f'<text x="{a_l-9}" y="{y+row_h/2+3.5:.1f}" text-anchor="end" font-size="9.8" font-weight="{"600" if c["is_focus"] else "500"}" fill="{COLORS["ochre"] if c["is_focus"] else COLORS["ink"]}">{html.escape(c["name"])}</text>')

        # Panel A bars
        w1 = max(3.0, sa(c["rent_1br_usd"]) - a_l)
        w2 = max(3.0, sa(c["rent_shared_usd"]) - a_l)
        parts.append(f'<rect x="{a_l}" y="{y+5:.1f}" width="{w1:.1f}" height="9.2" rx="2.5" fill="{col1}"/>')
        parts.append(f'<text x="{a_l+w1+5:.1f}" y="{y+12.8:.1f}" font-size="8.6" font-weight="600" fill="{COLORS["ochre"] if c["is_focus"] else COLORS["ink"]}" font-variant-numeric="tabular-nums">${c["rent_1br_usd"]:.0f}</text>')
        parts.append(f'<rect x="{a_l}" y="{y+16:.1f}" width="{w2:.1f}" height="8" rx="2" fill="{col2}"/>')
        parts.append(f'<text x="{a_l+w2+5:.1f}" y="{y+23.2:.1f}" font-size="8.1" fill="{COLORS["ink2"]}" font-variant-numeric="tabular-nums">${c["rent_shared_usd"]:.0f}</text>')

        # Panel B bars
        p1 = max(3.0, sb(c["rent_1br_to_wage_pct"]) - b_l)
        p2 = max(3.0, sb(c["rent_shared_to_wage_pct"]) - b_l)
        parts.append(f'<rect x="{b_l}" y="{y+5:.1f}" width="{p1:.1f}" height="9.2" rx="2.5" fill="{col1}"/>')
        parts.append(f'<text x="{b_l+p1+5:.1f}" y="{y+12.8:.1f}" font-size="8.6" font-weight="600" fill="{COLORS["ochre"] if c["is_focus"] else COLORS["ink"]}" font-variant-numeric="tabular-nums">{c["rent_1br_to_wage_pct"]:.0f}%</text>')
        parts.append(f'<rect x="{b_l}" y="{y+16:.1f}" width="{p2:.1f}" height="8" rx="2" fill="{col2}"/>')
        parts.append(f'<text x="{b_l+p2+5:.1f}" y="{y+23.2:.1f}" font-size="8.1" fill="{COLORS["ink2"]}" font-variant-numeric="tabular-nums" style="paint-order:stroke;stroke:#f7f7f6;stroke-width:3px;stroke-linejoin:round">{c["rent_shared_to_wage_pct"]:.0f}%</text>')

    parts.append("</svg>")
    return "".join(parts)


def svg_simulator(analysis: dict[str, Any]) -> str:
    scenarios = analysis["policy_scenarios"]
    W, H = 700, 168
    pad_l, pad_r, pad_t, pad_b = 44, 18, 28, 30
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b
    max_k = 128.0
    sy = lambda k: pad_t + plot_h - (k / max_k) * plot_h

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block">']
    for tick in (0, 30, 60, 90, 120):
        y = sy(tick)
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W-pad_r}" y2="{y:.1f}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l-7}" y="{y+3.2:.1f}" text-anchor="end" font-size="8.8" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">{tick}k</text>')

    slot = plot_w / len(scenarios)
    bw = 82.0
    short_names = [
        ("Current baseline", "18.6% public"),
        ("KYK national", "24.6% public"),
        ("KYK + 15k PBSA", "Hybrid scenario"),
        ("Eskişehir + 25k", "26.0% + PBSA"),
    ]

    for i, s in enumerate(scenarios):
        cx = pad_l + i * slot + slot / 2
        x0 = cx - bw / 2
        pub_k = s["public_occupied"] / 1000.0
        pbsa_k = s["pbsa_occupied"] / 1000.0
        unmet_k = s["unmet_deficit"] / 1000.0

        y_base = sy(0)
        y_pub = sy(pub_k)
        y_pbsa = sy(pub_k + pbsa_k)
        y_top = sy(pub_k + pbsa_k + unmet_k)

        clip_id = f"scClip{i}"
        parts.append(f'<clipPath id="{clip_id}"><rect x="{x0:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="{(y_base - y_top):.1f}" rx="5"/></clipPath>')
        parts.append(f'<g clip-path="url(#{clip_id})">')
        parts.append(f'<rect x="{x0:.1f}" y="{y_pub:.1f}" width="{bw:.1f}" height="{(y_base - y_pub):.1f}" fill="{COLORS["petrol"]}"/>')
        if pbsa_k > 0:
            parts.append(f'<rect x="{x0:.1f}" y="{y_pbsa:.1f}" width="{bw:.1f}" height="{(y_pub - y_pbsa):.1f}" fill="{COLORS["teal"]}"/>')
        parts.append(f'<rect x="{x0:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="{(y_pbsa - y_top):.1f}" fill="{COLORS["ochre_soft"]}"/>')
        parts.append("</g>")

        # Inner labels
        parts.append(f'<text x="{cx:.1f}" y="{(y_base + y_pub)/2 + 3:.1f}" text-anchor="middle" font-size="9.2" font-weight="600" fill="#ffffff" font-variant-numeric="tabular-nums">{pub_k:.1f}k</text>')
        if pbsa_k >= 10:
            parts.append(f'<text x="{cx:.1f}" y="{(y_pub + y_pbsa)/2 + 3:.1f}" text-anchor="middle" font-size="8.6" font-weight="600" fill="#ffffff" font-variant-numeric="tabular-nums">{pbsa_k:.0f}k PBSA</text>')
        if unmet_k >= 14:
            parts.append(f'<text x="{cx:.1f}" y="{(y_pbsa + y_top)/2 + 3:.1f}" text-anchor="middle" font-size="8.7" font-weight="600" fill="{COLORS["ink"]}" font-variant-numeric="tabular-nums">{unmet_k:.1f}k unmet</text>')

        # Top callout
        parts.append(f'<text x="{cx:.1f}" y="{y_top-14:.1f}" text-anchor="middle" font-size="9.3" font-weight="600" fill="{COLORS["ochre"] if i == 0 else COLORS["ink"]}" font-variant-numeric="tabular-nums">${s["scenario_weighted_cost_usd"]:.1f}/mo</text>')
        parts.append(f'<text x="{cx:.1f}" y="{y_top-4:.1f}" text-anchor="middle" font-size="8.1" fill="{COLORS["ink3"]}" font-variant-numeric="tabular-nums">{s["scenario_burden_pct"]:.1f}% of pay</text>')

        # X labels
        t1, t2 = short_names[i]
        parts.append(f'<text x="{cx:.1f}" y="{H-16}" text-anchor="middle" font-size="9.2" font-weight="600" fill="{COLORS["ink"]}">{html.escape(t1)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{H-5}" text-anchor="middle" font-size="8.0" fill="{COLORS["ink3"]}">{html.escape(t2)}</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_html(analysis: dict[str, Any], live_url: str) -> str:
    tr = analysis["national_benchmarks"]["turkiye"]
    uz = analysis["national_benchmarks"]["uzbekistan"]
    cities = {c["id"]: c for c in analysis["cities"]}
    tsh = cities["tashkent"]
    esk = cities["eskisehir"]
    scenarios = {s["id"]: s for s in analysis["policy_scenarios"]}
    kyk = scenarios["kyk_national"]
    hyb = scenarios["hybrid_kyk_pbsa"]
    esk_s = scenarios["eskisehir_plus_pbsa"]

    hero_uri = img_data_uri(ASSETS_DIR / "hero_banner.png", max_width=1280, as_jpeg=True)
    avatar_uri = img_data_uri(ASSETS_DIR / "author_dither.png")
    model_uri = img_data_uri(ASSETS_DIR / "policy_visual.png", max_width=760, as_jpeg=True)

    city_codes = {"tashkent": "TAS", "istanbul": "IST", "ankara": "ANK", "izmir": "IZM", "eskisehir": "ESK"}
    table_rows = []
    for c in analysis["cities"]:
        est_c = "*" if c["campus_students_status"] != "Official" else ""
        est_b = "*" if c["public_dorm_beds_status"] != "Official" else ""
        est_r = "*" if "Derived" in c["rent_1br_status"] else ""
        fee = "~$25 (300k UZS)" if c["is_focus"] else f"${c['dorm_fee_min_usd']:.0f}–${c['dorm_fee_max_usd']:.0f} + meal"
        pill_cls = "pill-high" if c["rent_1br_to_wage_pct"] >= 85 else ("pill-low" if c["rent_1br_to_wage_pct"] <= 50 else "")
        tr_cls = ' class="focus-row"' if c["is_focus"] else ""
        table_rows.append(f"""
        <tr{tr_cls}>
          <td><span class="city-code{' code-focus' if c['is_focus'] else ''}">{city_codes[c['id']]}</span> {html.escape(c['name'])} <span class="cc">{'UZ' if c['is_focus'] else 'TR'}</span></td>
          <td class="num">{c['campus_students']:,}{est_c}</td>
          <td class="num">{c['public_dorm_beds']:,}{est_b}</td>
          <td class="num strong">{c['dorm_coverage_pct']:.1f}%</td>
          <td class="num">${c['rent_1br_usd']:.0f}{est_r}</td>
          <td class="num">${c['rent_shared_usd']:.0f}</td>
          <td class="num">${c['entry_wage_usd']:.0f}</td>
          <td class="num"><span class="pill {pill_cls}">{c['rent_1br_to_wage_pct']:.1f}%</span></td>
          <td class="fee">{fee}</td>
        </tr>""")

    source_items = [
        ("UzNews / stat.uz (2025–26)", "1.535M UZB students, 215 HEIs, 98 in Tashkent", "https://www.uznews.uz/ru/news/110587"),
        ("MHOSI Official News (gov.uz, 2026)", "394 dorms, 160,985 national beds, 58% need coverage", "https://gov.uz/en/edu/news/view/209317"),
        ("Gazeta.uz Housing & TSTU (2026)", "741.5k full-time, 41% non-family, 152k renters", "https://www.gazeta.uz/ru/2026/08/20/students-uzb/"),
        ("Realting.uz / IMRI Rent (2026)", "Median 1-room apartment rent: $400/month (+14% YoY)", "https://realting.uz/news/one-bedroom-or-two-bedroom-apartment-tashkent"),
        ("Decree UP-115 (Lex.uz, 2026)", "1.36M UZS MROT & 440k UZS BHM; CBU FX archive", "https://www.lex.uz/uz/docs/8283680"),
        ("YÖK Statistics Portal (2025–26)", "4.05M formal campus students (excl. AÖF/AUZEF)", "https://istatistik.yok.gov.tr/"),
        ("GoFor GSB 2027 Budget Note (2026)", "996,306 KYK beds nationwide (~1M in 2026–27)", "https://go-for.org/wp-content/uploads/2026/11/Genclik-ve-Spor-Bakanligi-2027-Butcesi-Hakkinda-Bilgi-Notu.pdf"),
        ("Hürriyet & Milli Gazete KYK (2026)", "750–1,250 TRY (25–26), ≤1,590 (26–27) + 245 TRY/d meal", "https://www.hurriyet.com.tr/egitim/yeni-kyk-ucretleri-belli-oldu-aylik-ucret-1-590-tlye-yukseldi-43292083"),
        ("BETAM & Endeksa Rent (Late 2026)", "TRY/m² (Ist 466, Izm 330, Ank 294, Esk 224) × 55 m²", "https://betam.bahcesehir.edu.tr/kategori/ekonomik-arastirmalar/yayinlar/kiralik-konut-piyasasi-gorunumu/"),
        ("PwC Türkiye Min. Wage (2026)", "Net Asgari Ücret: 28,075.50 TRY/mo ($549 at 51.15 FX)", "https://www.pwc.com.tr/tr/hizmetlerimiz/insan-yonetimi-ve-organizasyon-danismanligi/sosyal-guvenlik-hizmetleri/bultenler/2025/2026-yili-asgari-ucreti-ve-asgari-ucret-destegi-hk.html"),
    ]
    sources_html = "".join(
        f'<a class="src" href="{html.escape(url)}"><span class="src-name">{html.escape(name)}</span><span class="src-desc">{html.escape(desc)}</span></a>'
        for name, desc, url in source_items
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Tashkent vs. Turkish University Cities — Student Housing &amp; KYK Brief</title>
<link href="https://api.fontshare.com/v2/css?f[]=switzer@400,500,600,700&display=swap" rel="stylesheet">
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    background: #ffffff;
    color: #171717;
    font-family: "Switzer", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  a {{ color: inherit; text-decoration: none; }}
  .page {{
    position: relative;
    width: 210mm;
    height: 297mm;
    padding: 13mm 14mm 12mm;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    page-break-after: always;
  }}
  .page:last-child {{ page-break-after: auto; }}
  .top-accent {{
    position: absolute; top: 0; left: 0; right: 0; height: 2.5pt;
    background: #164e63;
  }}
  .meta-bar {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 7.4pt; color: #737373; font-weight: 500;
    margin-bottom: 9pt;
  }}
  .meta-bar .right {{ font-variant-numeric: tabular-nums; }}
  h1 {{
    margin: 0 0 6pt;
    font-size: 19.5pt; font-weight: 600; line-height: 1.12;
    letter-spacing: -0.028em; color: #171717;
  }}
  .byline-row {{
    display: flex; align-items: center; justify-content: space-between; gap: 10pt;
    padding-bottom: 9pt; border-bottom: 0.75pt solid rgba(0,0,0,0.09);
    margin-bottom: 10pt;
  }}
  .author {{
    display: flex; align-items: center; gap: 6pt;
    font-size: 7.6pt; color: #525252;
  }}
  .author img {{ width: 15pt; height: 15pt; border-radius: 4pt; image-rendering: pixelated; }}
  .author strong {{ color: #171717; font-weight: 600; }}
  .head-links {{ display: flex; gap: 12pt; font-size: 7.4pt; font-weight: 500; color: #164e63; }}
  .head-links a {{ border-bottom: 0.5pt solid rgba(22,78,99,0.35); padding-bottom: 0.5pt; }}

  .banner {{
    margin: 0 0 9pt; padding: 5pt; border-radius: 6pt; background: #f0f4f5;
  }}
  .banner img {{
    display: block; width: 100%; height: 108pt;
    object-fit: cover; object-position: center 72%;
    border-radius: 4pt;
  }}
  .exec-title {{
    margin: 0 0 3.5pt; font-size: 9.8pt; font-weight: 600;
    letter-spacing: -0.012em; color: #171717;
  }}
  .exec-text {{
    margin: 0 0 9pt; font-size: 8.05pt; line-height: 1.42; color: #404040;
  }}

  /* KPI Strip (flat, zero vertical dividers) */
  .kpi-strip {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 14pt;
    padding: 8pt 0 9pt;
    border-top: 1pt solid #171717;
    border-bottom: 0.6pt solid rgba(0,0,0,0.1);
    margin-bottom: 10pt;
  }}
  .kpi-lbl {{
    display: flex; align-items: center; gap: 4pt;
    font-size: 7.0pt; font-weight: 500; color: #737373; margin-bottom: 2pt;
  }}
  .dot {{ width: 4.5pt; height: 4.5pt; border-radius: 99px; display: inline-block; }}
  .kpi-val {{
    font-size: 16pt; font-weight: 600; letter-spacing: -0.03em;
    color: #171717; line-height: 1.12; font-variant-numeric: tabular-nums;
  }}
  .kpi-sub {{ font-size: 6.6pt; color: #737373; margin-top: 2pt; line-height: 1.25; }}

  .fig-card {{
    background: #f7f7f6; border-radius: 7pt; padding: 9pt 11pt 7pt;
    margin-bottom: 10pt;
  }}
  .fig-head {{
    display: flex; justify-content: space-between; align-items: baseline; gap: 8pt;
    margin-bottom: 5pt;
  }}
  .fig-title {{ font-size: 8.8pt; font-weight: 600; color: #171717; letter-spacing: -0.01em; }}
  .fig-meta {{ font-size: 6.8pt; color: #737373; }}
  .fig-foot {{
    display: flex; justify-content: space-between; align-items: center;
    margin-top: 5pt; padding-top: 4pt; border-top: 0.5pt solid rgba(0,0,0,0.06);
    font-size: 6.4pt; color: #737373;
  }}
  .legend {{ display: flex; gap: 10pt; align-items: center; color: #525252; }}
  .leg-i {{ display: inline-flex; align-items: center; gap: 3.5pt; }}
  .l-dot {{ width: 5.5pt; height: 5.5pt; border-radius: 99px; display: inline-block; }}

  .footer {{
    margin-top: auto;
    padding-top: 6pt; border-top: 0.6pt solid rgba(0,0,0,0.09);
    display: flex; justify-content: space-between; align-items: center;
    font-size: 6.7pt; color: #737373;
  }}

  /* Page 2 sections */
  .p2-h2 {{
    margin: 0 0 3.5pt; font-size: 9.8pt; font-weight: 600;
    letter-spacing: -0.015em; color: #171717;
  }}
  .p2-p {{
    margin: 0 0 6pt; font-size: 7.5pt; line-height: 1.38; color: #404040;
  }}
  .sec-gap {{ margin-bottom: 9pt; }}

  table {{
    width: 100%; border-collapse: collapse; font-size: 6.9pt;
    font-variant-numeric: tabular-nums;
  }}
  th {{
    text-align: left; padding: 3.5pt 4pt; font-size: 6.3pt; font-weight: 600;
    color: #737373; border-bottom: 0.9pt solid #171717;
  }}
  td {{
    padding: 3.8pt 4pt; border-bottom: 0.5pt solid rgba(0,0,0,0.08);
    color: #171717; white-space: nowrap;
  }}
  th.num, td.num {{ text-align: right; }}
  td.strong {{ font-weight: 600; }}
  td.fee {{ color: #525252; font-size: 6.4pt; }}
  tr.focus-row td {{ background: rgba(184,83,20,0.065); }}
  .city-code {{
    display: inline-block; padding: 1pt 3.2pt; border-radius: 2.5pt;
    font-size: 5.7pt; font-weight: 600; color: #164e63;
    background: rgba(22,78,99,0.09); margin-right: 3pt;
  }}
  .code-focus {{ color: #b85314; background: rgba(184,83,20,0.12); }}
  .cc {{ font-size: 5.9pt; color: #737373; margin-left: 2pt; }}
  .pill {{
    display: inline-block; padding: 1pt 4.5pt; border-radius: 99px;
    font-size: 6.3pt; font-weight: 600; background: rgba(0,0,0,0.055); color: #525252;
  }}
  .pill-high {{ background: rgba(184,83,20,0.11); color: #b85314; }}
  .pill-low {{ background: rgba(15,107,103,0.11); color: #0f6b67; }}
  .tbl-note {{ margin: 3pt 0 0; font-size: 6.0pt; color: #737373; }}

  .takeaways {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 8pt;
    margin-bottom: 9pt;
  }}
  .tw {{
    background: #f7f7f6; border-radius: 6pt; padding: 7.5pt 8.5pt;
  }}
  .tw-bar {{ width: 16pt; height: 2pt; border-radius: 99px; margin-bottom: 4.5pt; }}
  .tw h3 {{ margin: 0 0 2.8pt; font-size: 7.7pt; font-weight: 600; color: #171717; letter-spacing: -0.01em; }}
  .tw p {{ margin: 0; font-size: 6.65pt; line-height: 1.36; color: #525252; }}

  .sources-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 0 14pt;
  }}
  .src {{
    display: flex; flex-direction: column; gap: 0.8pt;
    padding: 3.1pt 0; border-bottom: 0.45pt solid rgba(0,0,0,0.08);
  }}
  .src-name {{ font-size: 6.6pt; font-weight: 600; color: #164e63; }}
  .src-desc {{ font-size: 6.1pt; color: #525252; line-height: 1.24; }}

  .companion-strip {{
    margin-top: 9pt;
    display: grid; grid-template-columns: 82pt 1fr; gap: 11pt; align-items: center;
    padding: 6.5pt 10pt; border-radius: 7pt; background: #f1f5f8;
  }}
  .companion-strip img {{
    width: 100%; height: 44pt; object-fit: contain; border-radius: 4pt;
  }}
  .comp-title {{ font-size: 7.7pt; font-weight: 600; color: #171717; margin-bottom: 1.5pt; }}
  .comp-desc {{ font-size: 6.6pt; color: #525252; line-height: 1.34; margin-bottom: 2.5pt; }}
  .comp-url {{ font-size: 6.8pt; font-weight: 600; color: #0f6b67; }}
</style>
</head>
<body>
  <!-- PAGE 1 -->
  <section class="page">
    <div class="top-accent"></div>
    <div class="meta-bar">
      <span>Policy &amp; data brief · Higher education &amp; urban economics</span>
      <span class="right">December 2026 · Page 1 of 2</span>
    </div>

    <h1>Tashkent vs. Turkish university cities:<br>student dormitories and the KYK model</h1>

    <div class="byline-row">
      <div class="author">
        <img src="{avatar_uri}" alt="">
        <span><strong>Amirbek Raxmatillayev</strong> · Tashkent · FX: 12,148 UZS/USD, 51.15 TRY/USD (Dec 2026)</span>
      </div>
      <div class="head-links">
        <a href="{html.escape(live_url)}">Interactive explorer</a>
        <a href="{REPO_URL}">GitHub repository</a>
      </div>
    </div>

    <figure class="banner">
      <img src="{hero_uri}" alt="Comparative architectural illustration">
    </figure>

    <h2 class="exec-title">Executive summary</h2>
    <p class="exec-text">
      Uzbekistan's university enrollment reached {uz['total_enrolled_students']:,} in 2025–2026 across 215 institutions, with {tsh['total_enrolled_students']:,} students (37.7%) concentrated in Tashkent's 98 universities. Even after state and PPP construction lifted Tashkent to roughly {tsh['public_dorm_beds']:,} dormitory beds, an estimated {tsh['unmet_bed_deficit_est']:,} non-family full-time students still rent privately where a median 1-room flat costs ${tsh['rent_1br_usd']:.0f}/month (100% of an estimated $400 entry graduate paycheck). Benchmarking Tashkent against Istanbul, Ankara, Izmir, and Eskişehir clarifies what Türkiye's KYK system solves and where private PBSA is essential. Nationally, KYK covers {tr['dorm_coverage_pct']:.1f}% of face-to-face students ({tr['public_dorm_beds']:,} beds) at ${tr['dorm_fee_min_usd']:.0f}–${tr['dorm_fee_max_usd']:.0f}/month in 2025–2026 (~$19–$31 in 2026–2027) plus a ${tr['meal_subsidy_monthly_usd']:.0f}/month meal credit, yet megacity Istanbul drops to 4.9% while mid-sized Eskişehir reaches 26.0% alongside $241 1+1 rents. Pairing Türkiye's 24.6% public ratio (+16,806 beds) with 15,000 licensed PBSA beds cuts Tashkent's unmet deficit by 50.7%.
    </p>

    <div class="kpi-strip">
      <div>
        <div class="kpi-lbl"><span class="dot" style="background:#0f6b67"></span>Türkiye KYK national</div>
        <div class="kpi-val">{tr['dorm_coverage_pct']:.1f}%</div>
        <div class="kpi-sub">{tr['public_dorm_beds']:,} beds · 4.05M campus</div>
      </div>
      <div>
        <div class="kpi-lbl"><span class="dot" style="background:#b85314"></span>Tashkent dorm coverage</div>
        <div class="kpi-val">{tsh['dorm_coverage_pct']:.1f}%</div>
        <div class="kpi-sub">~52k beds · 9.0% of all enrolled</div>
      </div>
      <div>
        <div class="kpi-lbl"><span class="dot" style="background:#b85314"></span>Tashkent 1-room / pay</div>
        <div class="kpi-val">{tsh['rent_1br_to_wage_pct']:.0f}%</div>
        <div class="kpi-sub">$400 vs. $400 (Eskişehir {esk['rent_1br_to_wage_pct']:.0f}%)</div>
      </div>
      <div>
        <div class="kpi-lbl"><span class="dot" style="background:#164e63"></span>KYK fee + meal support</div>
        <div class="kpi-val">${tr['dorm_fee_min_usd']:.0f}–${tr['dorm_fee_max_usd']:.0f}</div>
        <div class="kpi-sub">+${tr['meal_subsidy_monthly_usd']:.0f}/mo meal (vs. $36 UZB)</div>
      </div>
    </div>

    <div class="fig-card">
      <div class="fig-head">
        <span class="fig-title">Figure 1. Public dormitory coverage across five university cities</span>
        <span class="fig-meta">% of face-to-face campus students</span>
      </div>
      {svg_coverage(analysis)}
      <div class="fig-foot">
        <div class="legend">
          <span class="leg-i"><span class="l-dot" style="background:#b85314"></span>Tashkent (focus)</span>
          <span class="leg-i"><span class="l-dot" style="background:#164e63"></span>Turkish benchmarks</span>
          <span class="leg-i"><span class="l-dot" style="background:#0f6b67"></span>KYK national ({tr['dorm_coverage_pct']:.1f}%)</span>
        </div>
        <span>*Estimated/range · Sources: YÖK, GSB/KYK, stat.uz, MHOSI (2025–26)</span>
      </div>
    </div>

    <div class="fig-card" style="margin-bottom:0">
      <div class="fig-head">
        <span class="fig-title">Figure 2. Private student rent levels and entry-wage burden</span>
        <span class="fig-meta">Late-2026 rents at Dec 2026 FX</span>
      </div>
      {svg_rent_and_burden(analysis)}
      <div class="fig-foot">
        <div class="legend">
          <span class="leg-i"><span class="l-dot" style="background:#164e63"></span>1-room / 1+1 flat</span>
          <span class="leg-i"><span class="l-dot" style="background:#5b8fa6"></span>Shared (2-way split)</span>
          <span class="leg-i"><span class="l-dot" style="background:#b85314"></span>Tashkent</span>
        </div>
        <span>Sources: IMRI 2026; Endeksa/BETAM × 55 m²; $549 TR min. wage; $400 UZ entry pay</span>
      </div>
    </div>

    <footer class="footer">
      <span>Amirbek Raxmatillayev · Tashkent vs. Turkish University Cities</span>
      <span>Verified 2025–2026 public data · Excludes AÖF, AUZEF &amp; sirtqi distance cohorts</span>
    </footer>
  </section>

  <!-- PAGE 2 -->
  <section class="page">
    <div class="top-accent"></div>
    <div class="meta-bar">
      <span>Tashkent vs. Turkish university cities · Scenario modeling &amp; recommendations</span>
      <span class="right">December 2026 · Page 2 of 2</span>
    </div>

    <div class="sec-gap">
      <h2 class="p2-h2">1. Modeling KYK and private PBSA scaling in Tashkent</h2>
      <p class="p2-p">
        Applying Uzbekistan's national 41% non-family housing share (Gazeta.uz / Legislative Chamber, 2026) to Tashkent's estimated {tsh['campus_students']:,} full-time students yields {hyb['non_family_need_students']:,} students needing non-family beds—leaving {hyb['baseline_unmet_deficit']:,} outside current university dorms (~52,000 beds). Matching Türkiye's {tr['dorm_coverage_pct']:.1f}% KYK ratio requires {kyk['new_public_beds_required']:,} new public beds (aligned with the 17,000-bed EBRD/PPP pipeline). Adding 15,000 licensed PBSA beds ($115/mo) cuts the deficit by {hyb['deficit_reduction_pct']:.1f}% to {hyb['unmet_deficit']:,} and lowers average cohort housing cost from ${hyb['baseline_weighted_cost_usd']:.1f} to ${hyb['scenario_weighted_cost_usd']:.1f}/mo (−{hyb['burden_relief_pp']:.1f} pp of entry pay). Reaching Eskişehir's 26.0% ratio plus 25,000 PBSA beds cuts unmet need by {esk_s['deficit_reduction_pct']:.1f}%.
      </p>
      <div class="fig-card" style="margin-bottom:0">
        <div class="fig-head">
          <span class="fig-title">Figure 3. Closing Tashkent's 62.7k non-family student bed deficit</span>
          <span class="fig-meta">114,677 students · Fixed-price accounting</span>
        </div>
        {svg_simulator(analysis)}
        <div class="fig-foot">
          <div class="legend">
            <span class="leg-i"><span class="l-dot" style="background:#164e63"></span>Public / PPP dorms ($25/mo)</span>
            <span class="leg-i"><span class="l-dot" style="background:#0f6b67"></span>Licensed PBSA ($115/mo)</span>
            <span class="leg-i"><span class="l-dot" style="background:#e6ab7c"></span>Unmet deficit → private ($200/mo)</span>
          </div>
          <span>Compositional shift only; no rent elasticity assumed</span>
        </div>
      </div>
    </div>

    <div class="sec-gap">
      <h2 class="p2-h2">2. Five-city comparative dataset</h2>
      <table>
        <thead>
          <tr>
            <th>City</th>
            <th class="num">Campus stud.</th>
            <th class="num">Dorm beds</th>
            <th class="num">Coverage</th>
            <th class="num">1-room</th>
            <th class="num">Shared</th>
            <th class="num">Entry pay</th>
            <th class="num">Rent / pay</th>
            <th style="text-align:right">Public dorm fee</th>
          </tr>
        </thead>
        <tbody>
          {"".join(table_rows)}
        </tbody>
      </table>
      <p class="tbl-note">*Derived estimate or reported range (see sources below). Turkish 1+1 rents multiply late-2026 Endeksa/BETAM city TRY/m² averages by a standard 55 m² flat. KYK 2026–27 tariff rose to ~$19–$31/mo.</p>
    </div>

    <h2 class="p2-h2">3. Three KYK policy takeaways for Uzbekistan</h2>
    <div class="takeaways">
      <div class="tw">
        <div class="tw-bar" style="background:#164e63"></div>
        <h3>Pair public dorms with PBSA</h3>
        <p>Istanbul's 4.9% KYK coverage shows megacity land costs constrain public dorms alone. Scaling private supply in Tashkent requires 10–15 year university occupancy contracts, New Tashkent campus plots, and strict pre-occupancy licensing—preventing evictions like the October 2026 TSTU PPP case.</p>
      </div>
      <div class="tw">
        <div class="tw-bar" style="background:#0f6b67"></div>
        <h3>Link support to living costs</h3>
        <p>KYK pairs low-cost beds ($15–$24 in 25–26; ~$19–$31 in 26–27) with a 245 TRY/day (~$144/mo) meal credit. Tashkent's 1 BHM ($36/mo) rent voucher covers 9.1% of a 1-room flat and misses informal leases. Indexing vouchers to IMRI data and simplifying ijara.soliq.uz boosts relief.</p>
      </div>
      <div class="tw">
        <div class="tw-bar" style="background:#b85314"></div>
        <h3>De-concentrate campuses</h3>
        <p>Tashkent holds 45.6% of Uzbekistan's universities. Eskişehir (26.0% KYK coverage, $241 1+1 rent) proves secondary student hubs keep housing inflation down. Expanding regional campuses and faculty capacity eases urban rent pressure and overcrowded lecture halls.</p>
      </div>
    </div>

    <div style="margin-bottom:4pt">
      <h2 class="p2-h2">4. Verified direct sources &amp; provenance</h2>
      <div class="sources-grid">
        {sources_html}
      </div>
    </div>

    <div class="companion-strip">
      <img src="{model_uri}" alt="Isometric student residence model">
      <div>
        <div class="comp-title">Explore the full interactive companion online</div>
        <div class="comp-desc">Adjust public dorm coverage, PBSA supply, and monthly student budget live in the 3-slider simulator, sort the five-city dataset, and browse all 27 verified references with full estimation notes.</div>
        <a class="comp-url" href="{html.escape(live_url)}">{html.escape(live_url)}</a>
      </div>
    </div>

    <footer class="footer">
      <span>Amirbek Raxmatillayev · Student Housing &amp; KYK Policy Explorer · Tashkent, December 2026</span>
      <span><a href="{REPO_URL}">github.com/rakhamir95/student-housing-kyk-explorer</a></span>
    </footer>
  </section>
</body>
</html>
"""


def build_pdf(live_url: str) -> None:
    analysis = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    html_text = render_html(analysis, live_url)
    browser = find_browser()

    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "brief.html"
        html_path.write_text(html_text, encoding="utf-8")
        profile_dir = Path(tmp) / "profile"
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-pdf-header-footer",
            "--virtual-time-budget=5000",
            f"--user-data-dir={profile_dir}",
            f"--print-to-pdf={OUTPUT_PDF}",
            html_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    size_kb = OUTPUT_PDF.stat().st_size / 1024.0
    print(f"Saved redesigned vector A4 PDF -> {OUTPUT_PDF} ({size_kb:.1f} KB)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate redesigned 2-page A4 student housing policy brief PDF.")
    parser.add_argument(
        "--live-url",
        default="https://rakhamir95.github.io/student-housing-kyk-explorer/",
        help="Live GitHub Pages URL to embed in the PDF.",
    )
    args = parser.parse_args()
    build_pdf(args.live_url)


if __name__ == "__main__":
    main()
