# Student Housing & KYK Policy Explorer: Tashkent vs. Turkish University Cities

Comparative urban-economics dataset, reproducible Python pipeline, interactive static dashboard, and 2-page policy brief comparing university student dormitory coverage and private rent pressure across **Tashkent, Istanbul, Ankara, Izmir, and Eskişehir**.

**Author:** Amirbek Raxmatillayev (Tashkent, Uzbekistan)  
**Live Interactive Explorer:** https://rakhamir95.github.io/student-housing-kyk-explorer/  
**2-Page Policy Brief (PDF):** [Tashkent_Turkiye_Student_Housing_Brief.pdf](./Tashkent_Turkiye_Student_Housing_Brief.pdf)

---

## Core Findings (2025–2026 Verified Data, Mid-Dec 2026 FX)

| City | Campus Students | Public Dorm Beds | Coverage | 1-Room / 1+1 Rent (USD) | Shared (2-Way) | Entry Wage (USD) | 1-Room / Wage |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Tashkent (UZB)** | 279,700 *(Est.)* | 52,000 *(Range)* | **18.6%** | **\$400** | \$200 | \$400 *(Est.)* | **100.0%** |
| **Istanbul (TÜR)** | 1,193,992 *(Est.)* | 59,000 *(Range)* | 4.9% | \$501 *(Est.)* | \$251 | \$549 | 91.3% |
| **Ankara (TÜR)** | 342,031 *(Est.)* | 45,318 *(Range)* | 13.2% | \$316 *(Est.)* | \$158 | \$549 | 57.6% |
| **Izmir (TÜR)** | 256,535 | 42,386 | 16.5% | \$355 *(Est.)* | \$177 | \$549 | 64.6% |
| **Eskişehir (TÜR)** | 67,500 *(Est.)* | 17,522 | **26.0%** | \$241 *(Est.)* | \$120 | \$549 | **43.9%** |

- **Türkiye KYK National Benchmark:** 996,306 beds across 4,053,042 face-to-face (`örgün`) students (**24.6%**), priced at \$15–\$24/month in the matched 2025–2026 tariff (raised in Sep 2026 to ~\$19–\$31/month for 2026–2027) plus a 245 TRY/day (~\$144/month) meal credit.
- **Tashkent Hybrid Policy Scenario:** Matching Türkiye's 24.6% public coverage (+16,806 public beds) alongside 15,000 licensed PBSA beds (\$115/month) cuts Tashkent's estimated 62,677 unmet non-family bed deficit by **50.7%** (to 30,871) and lowers cohort average monthly housing cost from \$120.5 to \$83.7.

---

## Repository Structure

- `index.html`, `styles.css`, `app.js` : Static GitHub Pages dashboard (interactive city charts, 3-slider KYK/PBSA policy simulator, filterable source register).
- `data/housing_dataset.json` : Primary dataset with explicit provenance tags and ranges.
- `data/sources.md` : Full source list, estimation formulas, and data limitations.
- `scripts/analyze.py` : Recomputes `data/analysis_output.json`, `data/dashboard_data.js`, and 300-DPI charts in `charts/`.
- `scripts/build_pdf.py` : Generates the 2-page A4 brief (`Tashkent_Turkiye_Student_Housing_Brief.pdf`).

---

## Reproducing Locally

```bash
pip install matplotlib pymupdf pillow
python scripts/analyze.py
python scripts/build_pdf.py --live-url "https://rakhamir95.github.io/student-housing-kyk-explorer/"
```
