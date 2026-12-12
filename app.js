(() => {
  "use strict";

  const PALETTE = {
    petrol: "#154563",
    petrolLight: "#4A7C9B",
    ochre: "#B85314",
    ochreSoft: "#E2A679",
    teal: "#0F6562",
    slate: "#607282",
    ink: "#121D26",
    muted: "#3D4D5B",
    grid: "#D8E2EA",
  };

  const UZ_SOURCE_IDS = new Set([
    "stat_uz_he",
    "stat_uz_wages",
    "mhosi_dorms",
    "uzdaily_ppp",
    "gazeta_uz_housing",
    "gazeta_dorm_fees",
    "gazeta_tstu_eviction",
    "tashkent_dorms_uz",
    "imri_rent",
    "uz_decree_up115",
    "cbu_fx",
  ]);

  let dataset = null;
  let activeMetric = "coverage";
  let chartInstance = null;

  const fmtInt = (n) => Math.round(n).toLocaleString("en-US");
  const fmtUsd = (n, decimals = 0) =>
    "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });

  async function loadAnalysisData() {
    if (window.location.protocol.startsWith("http")) {
      try {
        const res = await fetch("./data/analysis_output.json", { cache: "no-store" });
        if (res.ok) {
          return await res.json();
        }
      } catch (_err) {
        // Fallback cleanly to generated script bundle when running offline or via file://
      }
    }
    if (window.HOUSING_ANALYSIS) {
      return window.HOUSING_ANALYSIS;
    }
    throw new Error("Could not load housing dataset.");
  }

  function renderKpiStrip(data) {
    const strip = document.getElementById("kpi-strip");
    const tr = data.national_benchmarks.turkiye;
    const uz = data.national_benchmarks.uzbekistan;
    const tsh = data.cities.find((c) => c.id === "tashkent");
    const esk = data.cities.find((c) => c.id === "eskisehir");

    const cards = [
      {
        label: "Türkiye KYK National Coverage",
        value: `${tr.dorm_coverage_pct.toFixed(1)}%`,
        cls: "kpi-value--policy",
        detail: `${fmtInt(tr.public_dorm_beds)} public beds across ${fmtInt(tr.campus_students)} face-to-face students (GSB & YÖK 2025–26).`,
      },
      {
        label: "Tashkent Public Dorm Coverage",
        value: `${tsh.dorm_coverage_pct.toFixed(1)}%`,
        cls: "kpi-value--focus",
        detail: `~${fmtInt(tsh.public_dorm_beds)} beds across ~${fmtInt(tsh.campus_students)} est. full-time students (9.0% of all 579k enrolled).`,
      },
      {
        label: "Tashkent 1-Room Rent vs. Entry Pay",
        value: `${tsh.rent_1br_to_wage_pct.toFixed(0)}%`,
        cls: "kpi-value--focus",
        detail: `$${tsh.rent_1br_usd.toFixed(0)}/mo IMRI median equals a full $400 entry graduate pay (vs. ${esk.rent_1br_to_wage_pct.toFixed(0)}% in Eskişehir).`,
      },
      {
        label: "KYK Monthly Fee + Meal Support",
        value: `$${tr.dorm_fee_min_usd.toFixed(0)}–$${tr.dorm_fee_max_usd.toFixed(0)}`,
        cls: "",
        detail: `2025–26 Tip 1–6 rent (up to ~$31 in 2026–27) plus ~$${tr.meal_subsidy_monthly_usd.toFixed(0)}/mo food credit (vs. $${uz.rent_subsidy_tashkent_usd.toFixed(0)} UZB voucher).`,
      },
    ];

    strip.innerHTML = cards
      .map(
        (c) => `
      <div class="kpi-cell">
        <span class="kpi-label">${c.label}</span>
        <strong class="kpi-value ${c.cls}">${c.value}</strong>
        <p class="kpi-detail">${c.detail}</p>
      </div>`
      )
      .join("");
  }

  function renderCityTable(data) {
    const tbody = document.getElementById("city-table-body");
    const numWithSlot = (text, badge) =>
      `<span class="num-cell"><span class="num-digits">${text}</span><span class="status-slot">${
        badge ? `<span class="status-tag">${badge}</span>` : ""
      }</span></span>`;

    tbody.innerHTML = data.cities
      .map((c) => {
        const campusBadge = c.campus_students_status !== "Official" ? "Est." : "";
        const bedsBadge = c.public_dorm_beds_status !== "Official" ? "Range" : "";
        const rentBadge = c.rent_1br_status.includes("Derived") ? "Est." : "";
        const feeText =
          c.id === "tashkent"
            ? `~$${c.dorm_fee_max_usd.toFixed(0)}/mo (300k UZS)`
            : `$${c.dorm_fee_min_usd.toFixed(0)}–$${c.dorm_fee_max_usd.toFixed(0)}/mo (+meal; 26–27 ≤$31)`;

        return `
        <tr class="${c.is_focus ? "is-focus-row" : ""}">
          <td>${c.name}, ${c.country}</td>
          <td class="num">${numWithSlot(fmtInt(c.campus_students), campusBadge)}</td>
          <td class="num">${numWithSlot(fmtInt(c.public_dorm_beds), bedsBadge)}</td>
          <td class="num">${c.dorm_coverage_pct.toFixed(1)}%</td>
          <td class="num">${numWithSlot(fmtUsd(c.rent_1br_usd), rentBadge)}</td>
          <td class="num">${fmtUsd(c.rent_shared_usd)}</td>
          <td class="num">${fmtUsd(c.entry_wage_usd)}</td>
          <td class="num">${c.rent_1br_to_wage_pct.toFixed(1)}%</td>
          <td>${feeText}</td>
        </tr>`;
      })
      .join("");
  }

  function getChartSpec(metric, data) {
    const trNat = data.national_benchmarks.turkiye.dorm_coverage_pct;
    const uzNat = data.national_benchmarks.uzbekistan.dorm_coverage_pct;

    if (metric === "coverage") {
      const sorted = [...data.cities].sort((a, b) => b.dorm_coverage_pct - a.dorm_coverage_pct);
      return {
        title: "Public Dormitory Coverage (% of Campus / Face-to-Face Students)",
        caption: `Benchmark lines: Türkiye KYK national average ${trNat.toFixed(1)}% and Uzbekistan national full-time coverage ${uzNat.toFixed(1)}%.`,
        footnote: "Sources: YÖK (2025–26), GSB/KYK (2025–26), stat.uz, and MHOSI (2025–26). Excludes open/distance learners (AÖF, AUZEF, sirtqi).",
        findingHtml: `<strong>Megacity compression hits both countries.</strong> Türkiye reaches ${trNat.toFixed(1)}% KYK coverage nationally and 26.0% in Eskişehir, yet drops to 4.9% in Istanbul and 13.2% in Ankara. Tashkent sits at ~18.6% of full-time students (9.0% of all 579,000 enrolled), leaving an estimated 62,677 non-family students outside university dorms.`,
        cities: sorted,
        unit: "%",
        maxVal: 35,
        refLines: [
          { value: trNat, label: `Türkiye KYK Nat. (${trNat.toFixed(1)}%)`, color: PALETTE.teal, pos: "bottom-right" },
          { value: uzNat, label: `Uzbekistan Nat. (${uzNat.toFixed(1)}%)`, color: PALETTE.slate, pos: "bottom-left" },
        ],
        datasets: [
          {
            label: "Public Dorm Coverage (%)",
            data: sorted.map((c) => c.dorm_coverage_pct),
            backgroundColor: sorted.map((c) => (c.is_focus ? PALETTE.ochre : PALETTE.petrol)),
            borderRadius: 3,
            barThickness: 28,
          },
        ],
      };
    }

    if (metric === "rent_usd") {
      const sorted = [...data.cities].sort((a, b) => b.rent_1br_usd - a.rent_1br_usd);
      return {
        title: "Private Student Rent Levels (USD per Month, Dec 2026 FX)",
        caption: "Compares median 1-room / 1+1 flats against a 2-student shared split (50% of unit rent).",
        footnote: "Sources: IMRI 2026 for Tashkent ($400); Endeksa/BETAM late-2026 TRY/m² × 55 m² for Turkish cities at 51.15 TRY/USD.",
        findingHtml: `<strong>Tashkent's $400 1-room median exceeds three of the four Turkish cities.</strong> Only Istanbul ($501) sits higher in USD. Izmir ($355), Ankara ($316), and Eskişehir ($241) all offer cheaper private 1+1 flats while paying higher nominal entry wages ($549 net minimum wage).`,
        cities: sorted,
        unit: "$",
        maxVal: 560,
        refLines: [],
        datasets: [
          {
            label: "1-Room / 1+1 Flat (USD)",
            data: sorted.map((c) => c.rent_1br_usd),
            backgroundColor: sorted.map((c) => (c.is_focus ? PALETTE.ochre : PALETTE.petrol)),
            borderRadius: 3,
          },
          {
            label: "Shared Room (2-Way Split, USD)",
            data: sorted.map((c) => c.rent_shared_usd),
            backgroundColor: sorted.map((c) => (c.is_focus ? PALETTE.ochreSoft : PALETTE.petrolLight)),
            borderRadius: 3,
          },
        ],
      };
    }

    const sorted = [...data.cities].sort((a, b) => b.rent_1br_to_wage_pct - a.rent_1br_to_wage_pct);
    return {
      title: "Rent-to-Entry-Wage Burden (% of Monthly Entry Pay)",
      caption: "Share of Türkiye's 2026 net minimum wage ($549) or Tashkent's estimated entry graduate wage ($400).",
      footnote: "Note: Under Uzbekistan's statutory minimum wage ($112), a Tashkent 1-room flat reaches 357%. Using Tashkent's $400 entry graduate pay keeps the comparison conservative.",
      findingHtml: `<strong>Solo renting absorbs 100% of an entry graduate's paycheck in Tashkent</strong> and 91% in Istanbul. Even sharing a 1-room flat two ways consumes 50% of entry pay in Tashkent, compared with 29% in Ankara and 22% in Eskişehir (below the 30% housing stress threshold).`,
      cities: sorted,
      unit: "%",
      maxVal: 115,
      refLines: [{ value: 30, label: "30% Housing-Stress Threshold", color: PALETTE.teal, pos: "top" }],
      datasets: [
        {
          label: "1-Room / 1+1 Rent (% of Entry Wage)",
          data: sorted.map((c) => c.rent_1br_to_wage_pct),
          backgroundColor: sorted.map((c) => (c.is_focus ? PALETTE.ochre : PALETTE.petrol)),
          borderRadius: 3,
        },
        {
          label: "Shared Room (% of Entry Wage)",
          data: sorted.map((c) => c.rent_shared_to_wage_pct),
          backgroundColor: sorted.map((c) => (c.is_focus ? PALETTE.ochreSoft : PALETTE.petrolLight)),
          borderRadius: 3,
        },
      ],
    };
  }

  function renderSvgFallback(spec) {
    const container = document.getElementById("svg-chart-fallback");
    const canvas = document.getElementById("cityComparisonChart");
    canvas.hidden = true;
    container.hidden = false;

    const width = 660;
    const rowH = spec.datasets.length > 1 ? 56 : 48;
    const topPad = 24;
    const leftPad = 104;
    const rightPad = 70;
    const plotW = width - leftPad - rightPad;
    const height = topPad + spec.cities.length * rowH + 34;

    const scaleX = (v) => leftPad + (v / spec.maxVal) * plotW;
    const fmtVal = (v) => (spec.unit === "$" ? `$${Math.round(v)}` : `${Number(v).toFixed(1)}%`);

    let svg = `<svg viewBox="0 0 ${width} ${height}" width="100%" aria-label="${spec.title}">`;
    // Grid ticks
    const tickCount = 5;
    for (let i = 0; i <= tickCount; i++) {
      const val = (spec.maxVal / tickCount) * i;
      const x = scaleX(val);
      svg += `<line x1="${x}" y1="${topPad - 6}" x2="${x}" y2="${height - 26}" stroke="${PALETTE.grid}" stroke-width="1"/>`;
      svg += `<text x="${x}" y="${height - 8}" text-anchor="middle" font-size="11" fill="${PALETTE.muted}" font-family="IBM Plex Mono, monospace">${spec.unit === "$" ? "$" + Math.round(val) : Math.round(val) + "%"}</text>`;
    }

    // Reference lines
    spec.refLines.forEach((r) => {
      const x = scaleX(r.value);
      svg += `<line x1="${x}" y1="${topPad - 6}" x2="${x}" y2="${height - 26}" stroke="${r.color}" stroke-width="1.6" stroke-dasharray="5 4"/>`;
      svg += `<text x="${x + 4}" y="${topPad - 10}" font-size="10.5" font-weight="600" fill="${r.color}">${r.label}</text>`;
    });

    // Bars
    spec.cities.forEach((city, idx) => {
      const yBase = topPad + idx * rowH;
      svg += `<text x="${leftPad - 10}" y="${yBase + rowH / 2 + 4}" text-anchor="end" font-size="13" font-weight="${city.is_focus ? "700" : "600"}" fill="${city.is_focus ? PALETTE.ochre : PALETTE.ink}">${city.name}</text>`;
      if (spec.datasets.length === 1) {
        const val = spec.datasets[0].data[idx];
        const bw = Math.max(2, scaleX(val) - leftPad);
        const col = spec.datasets[0].backgroundColor[idx];
        svg += `<rect x="${leftPad}" y="${yBase + 10}" width="${bw}" height="24" rx="3" fill="${col}"/>`;
        svg += `<text x="${leftPad + bw + 8}" y="${yBase + 27}" font-size="12" font-weight="600" fill="${city.is_focus ? PALETTE.ochre : PALETTE.ink}" font-family="IBM Plex Mono, monospace">${fmtVal(val)}</text>`;
      } else {
        const v1 = spec.datasets[0].data[idx];
        const v2 = spec.datasets[1].data[idx];
        const bw1 = Math.max(2, scaleX(v1) - leftPad);
        const bw2 = Math.max(2, scaleX(v2) - leftPad);
        svg += `<rect x="${leftPad}" y="${yBase + 7}" width="${bw1}" height="18" rx="2" fill="${spec.datasets[0].backgroundColor[idx]}"/>`;
        svg += `<text x="${leftPad + bw1 + 6}" y="${yBase + 20}" font-size="11.5" font-weight="600" fill="${city.is_focus ? PALETTE.ochre : PALETTE.ink}" font-family="IBM Plex Mono, monospace">${fmtVal(v1)}</text>`;
        svg += `<rect x="${leftPad}" y="${yBase + 28}" width="${bw2}" height="16" rx="2" fill="${spec.datasets[1].backgroundColor[idx]}"/>`;
        svg += `<text x="${leftPad + bw2 + 6}" y="${yBase + 40}" font-size="11" fill="${PALETTE.muted}" font-family="IBM Plex Mono, monospace">${fmtVal(v2)}</text>`;
      }
    });

    svg += "</svg>";
    container.innerHTML = svg;
  }

  function renderMainChart(metric, data) {
    const spec = getChartSpec(metric, data);
    document.getElementById("chart-title").textContent = spec.title;
    document.getElementById("chart-caption").textContent = spec.caption;
    document.getElementById("chart-footnote").textContent = spec.footnote;
    document.getElementById("dynamic-finding").innerHTML = spec.findingHtml;

    if (typeof window.Chart !== "function") {
      renderSvgFallback(spec);
      return;
    }

    const canvas = document.getElementById("cityComparisonChart");
    const fallback = document.getElementById("svg-chart-fallback");
    canvas.hidden = false;
    fallback.hidden = true;

    if (chartInstance) {
      chartInstance.destroy();
    }

    const refLinePlugin = {
      id: "refLines",
      afterDatasetsDraw(chart) {
        if (!spec.refLines.length) return;
        const { ctx, chartArea, scales } = chart;
        ctx.save();
        spec.refLines.forEach((r, idx) => {
          const x = scales.x.getPixelForValue(r.value);
          ctx.beginPath();
          ctx.setLineDash(idx === 0 ? [6, 4] : [2, 3]);
          ctx.strokeStyle = r.color;
          ctx.lineWidth = 1.6;
          ctx.moveTo(x, chartArea.top);
          ctx.lineTo(x, chartArea.bottom);
          ctx.stroke();
          ctx.setLineDash([]);

          ctx.font = "600 11.5px 'Source Sans 3', sans-serif";
          ctx.textBaseline = "middle";
          const textW = ctx.measureText(r.label).width;
          let tx = x + 6;
          let ty = chartArea.top - 12;
          ctx.textAlign = "left";

          if (r.pos === "bottom-right") {
            tx = x + 6;
            ty = chartArea.bottom - 18;
            ctx.textAlign = "left";
            if (tx + textW > chart.width - 8) {
              tx = x - 6;
              ty = chartArea.bottom - 36;
              ctx.textAlign = "right";
            }
          } else if (r.pos === "bottom-left") {
            tx = x - 6;
            ty = chartArea.bottom - 18;
            ctx.textAlign = "right";
          } else {
            tx = x + 4;
            ty = chartArea.top - 12;
            ctx.textAlign = "left";
            if (tx + textW > chart.width - 8) {
              tx = chart.width - textW - 8;
            }
          }

          // Draw clean opaque paper backing behind annotation label
          const padX = 4;
          const boxX = ctx.textAlign === "right" ? tx - textW - padX : tx - padX;
          ctx.fillStyle = "rgba(253, 254, 255, 0.94)";
          ctx.fillRect(boxX, ty - 8, textW + padX * 2, 16);

          ctx.fillStyle = r.color;
          ctx.fillText(r.label, tx, ty);
        });
        ctx.restore();
      },
    };

    const valueLabelPlugin = {
      id: "valueLabels",
      afterDatasetsDraw(chart) {
        const { ctx } = chart;
        ctx.save();
        ctx.font = "600 11.5px 'IBM Plex Mono', monospace";
        ctx.textBaseline = "middle";
        chart.data.datasets.forEach((ds, dsIdx) => {
          const meta = chart.getDatasetMeta(dsIdx);
          meta.data.forEach((bar, i) => {
            const val = ds.data[i];
            const text = spec.unit === "$" ? `$${Math.round(val)}` : `${Number(val).toFixed(1)}%`;
            const isFocus = spec.cities[i].is_focus && dsIdx === 0;
            const tw = ctx.measureText(text).width;
            ctx.fillStyle = "rgba(253, 254, 255, 0.92)";
            ctx.fillRect(bar.x + 4, bar.y - 7.5, tw + 6, 15);
            ctx.fillStyle = isFocus ? PALETTE.ochre : dsIdx === 0 ? PALETTE.ink : PALETTE.muted;
            ctx.fillText(text, bar.x + 7, bar.y);
          });
        });
        ctx.restore();
      },
    };

    chartInstance = new window.Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: spec.cities.map((c) => c.name),
        datasets: spec.datasets,
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        layout: { padding: { right: 64, top: 24 } },
        plugins: {
          legend: {
            display: spec.datasets.length > 1,
            position: "bottom",
            labels: {
              color: PALETTE.muted,
              font: { family: "'Source Sans 3', sans-serif", size: 12.5, weight: "600" },
              boxWidth: 14,
            },
          },
          tooltip: {
            backgroundColor: PALETTE.ink,
            titleFont: { family: "'Source Sans 3', sans-serif", size: 13 },
            bodyFont: { family: "'IBM Plex Mono', monospace", size: 12 },
            callbacks: {
              label(ctx) {
                const v = ctx.parsed.x;
                return spec.unit === "$"
                  ? ` ${ctx.dataset.label}: $${Math.round(v)}/mo`
                  : ` ${ctx.dataset.label}: ${Number(v).toFixed(1)}%`;
              },
            },
          },
        },
        scales: {
          x: {
            min: 0,
            max: spec.maxVal,
            grid: { color: PALETTE.grid },
            ticks: {
              color: PALETTE.muted,
              font: { family: "'IBM Plex Mono', monospace", size: 11.5 },
              callback: (v) => (spec.unit === "$" ? `$${v}` : `${v}%`),
            },
          },
          y: {
            grid: { display: false },
            ticks: {
              color: (ctx) => (spec.cities[ctx.index]?.is_focus ? PALETTE.ochre : PALETTE.ink),
              font: { family: "'Source Sans 3', sans-serif", size: 13.5, weight: "600" },
            },
          },
        },
      },
      plugins: [refLinePlugin, valueLabelPlugin],
    });
  }

  function simulatePolicy(data, targetPct, pbsaBeds, budgetUsd) {
    const tsh = data.cities.find((c) => c.id === "tashkent");
    const cnst = data.metadata.methodology_constants;
    const campusStudents = tsh.campus_students;
    const currentPublic = tsh.public_dorm_beds;
    const nonFamilyNeed = Math.round(campusStudents * cnst.uzbekistan_non_family_housing_share);

    const publicFee = tsh.dorm_fee_mid_usd;
    const pbsaFee = Number(cnst.tashkent_pbsa_monthly_usd);
    const privateShared = tsh.rent_shared_usd;
    const entryWage = tsh.entry_wage_usd;
    const subsidyUsd = tsh.rent_subsidy_usd;

    const baselineUnmet = Math.max(0, nonFamilyNeed - currentPublic);
    const baselineWeightedCost =
      (currentPublic * publicFee + baselineUnmet * privateShared) / nonFamilyNeed;
    const baselineBurden = (baselineWeightedCost / entryWage) * 100;

    const baselineCov = (currentPublic / campusStudents) * 100;
    const targetPublicBeds =
      targetPct <= Math.round(baselineCov * 10) / 10 + 1e-9
        ? currentPublic
        : Math.max(currentPublic, Math.round(campusStudents * (targetPct / 100)));
    const newPublicRequired = Math.max(0, targetPublicBeds - currentPublic);

    const publicOccupied = Math.min(nonFamilyNeed, targetPublicBeds);
    const remAfterPublic = Math.max(0, nonFamilyNeed - publicOccupied);
    const pbsaOccupied = Math.min(remAfterPublic, Math.max(0, Math.round(pbsaBeds)));
    const unmetDeficit = Math.max(0, remAfterPublic - pbsaOccupied);

    const totalManaged = publicOccupied + pbsaOccupied;
    const managedNeedCov = (totalManaged / nonFamilyNeed) * 100;
    const totalCampusCov = ((targetPublicBeds + pbsaBeds) / campusStudents) * 100;

    const deficitCutPct = baselineUnmet > 0 ? ((baselineUnmet - unmetDeficit) / baselineUnmet) * 100 : 0;
    const scenarioCost =
      (publicOccupied * publicFee + pbsaOccupied * pbsaFee + unmetDeficit * privateShared) / nonFamilyNeed;
    const scenarioBurden = (scenarioCost / entryWage) * 100;
    const monthlySave = baselineWeightedCost - scenarioCost;
    const burdenReliefPp = baselineBurden - scenarioBurden;

    return {
      nonFamilyNeed,
      baselineUnmet,
      newPublicRequired,
      publicOccupied,
      pbsaOccupied,
      totalManaged,
      unmetDeficit,
      managedNeedCov,
      totalCampusCov,
      deficitCutPct,
      scenarioCost,
      scenarioBurden,
      monthlySave,
      annualSave: Math.round(monthlySave * 10),
      burdenReliefPp,
      budgetUsd,
      publicFee,
      pbsaFee,
      privateShared,
      privateWithSubsidy: Math.max(0, privateShared - subsidyUsd),
      soloRent: tsh.rent_1br_usd,
    };
  }

  function renderSimulatorOutputs(sim) {
    document.getElementById("out-unmet").textContent = fmtInt(sim.unmetDeficit);
    document.getElementById("out-unmet-delta").textContent =
      sim.deficitCutPct > 0.05
        ? `${sim.deficitCutPct.toFixed(1)}% below ${fmtInt(sim.baselineUnmet)} baseline`
        : `Baseline unmet demand (${fmtInt(sim.baselineUnmet)} students)`;

    document.getElementById("out-new-public").textContent = fmtInt(sim.newPublicRequired);
    document.getElementById("out-total-managed").textContent = `${fmtInt(sim.totalManaged)} managed beds total`;

    document.getElementById("out-avg-cost").textContent = fmtUsd(sim.scenarioCost, 1);
    document.getElementById("out-cost-delta").textContent =
      sim.monthlySave > 0.05
        ? `-${fmtUsd(sim.monthlySave, 1)}/mo (-${sim.burdenReliefPp.toFixed(1)} pp of entry pay)`
        : `${sim.scenarioBurden.toFixed(1)}% of $400 entry graduate pay`;

    document.getElementById("out-need-cov").textContent = `${sim.managedNeedCov.toFixed(1)}%`;
    document.getElementById("out-annual-save").textContent =
      sim.annualSave > 0
        ? `${fmtUsd(sim.annualSave)} saved per 10-month academic year`
        : "No change from current baseline";

    document.getElementById("out-campus-cov").textContent = `${sim.totalCampusCov.toFixed(1)}% of all full-time students`;

    // Stacked horizontal SVG allocation bar
    const total = sim.nonFamilyNeed;
    const wPub = (sim.publicOccupied / total) * 100;
    const wPbsa = (sim.pbsaOccupied / total) * 100;
    const wUnmet = Math.max(0, 100 - wPub - wPbsa);

    const svgWrap = document.getElementById("sim-bar-svg");
    svgWrap.innerHTML = `
      <svg viewBox="0 0 600 54" width="100%" role="img" aria-label="Public dorms ${wPub.toFixed(1)}%, PBSA ${wPbsa.toFixed(1)}%, Unmet private rentals ${wUnmet.toFixed(1)}%">
        <rect x="0" y="6" width="${(wPub * 6).toFixed(1)}" height="36" fill="${PALETTE.petrol}" />
        <rect x="${(wPub * 6).toFixed(1)}" y="6" width="${(wPbsa * 6).toFixed(1)}" height="36" fill="${PALETTE.teal}" />
        <rect x="${((wPub + wPbsa) * 6).toFixed(1)}" y="6" width="${(wUnmet * 6).toFixed(1)}" height="36" fill="${PALETTE.ochreSoft}" stroke="${PALETTE.ochre}" stroke-width="1" />
        ${wPub >= 12 ? `<text x="${(wPub * 3).toFixed(1)}" y="28" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="600" font-family="IBM Plex Mono, monospace">${(sim.publicOccupied / 1000).toFixed(1)}k</text>` : ""}
        ${wPbsa >= 9 ? `<text x="${((wPub + wPbsa / 2) * 6).toFixed(1)}" y="28" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="600" font-family="IBM Plex Mono, monospace">${(sim.pbsaOccupied / 1000).toFixed(1)}k</text>` : ""}
        ${wUnmet >= 10 ? `<text x="${((wPub + wPbsa + wUnmet / 2) * 6).toFixed(1)}" y="28" text-anchor="middle" fill="${PALETTE.ink}" font-size="12" font-weight="600" font-family="IBM Plex Mono, monospace">${(sim.unmetDeficit / 1000).toFixed(1)}k</text>` : ""}
      </svg>
    `;

    // Budget feasibility check
    document.getElementById("out-budget-echo").textContent = fmtUsd(sim.budgetUsd);
    const gapShared = Math.max(0, sim.privateShared - sim.budgetUsd);
    const summaryEl = document.getElementById("out-budget-summary");
    if (sim.budgetUsd >= sim.soloRent) {
      summaryEl.textContent = `Covers every tier in Tashkent, including a median solo 1-room flat ($400/mo), though it still matches or exceeds a typical entry graduate wage.`;
    } else if (sim.budgetUsd >= sim.privateShared) {
      summaryEl.textContent = `Covers a shared 1-room flat ($200/mo) and licensed PBSA ($115/mo) in Tashkent, plus shared housing in Eskişehir ($120), Ankara ($158), and Izmir ($177).`;
    } else if (sim.budgetUsd >= sim.pbsaFee) {
      summaryEl.textContent = `Short by ${fmtUsd(gapShared)}/mo for an unsubsidized shared private flat ($200/mo), yet enough for licensed PBSA ($115/mo). Mid-tier PBSA beds bridge this affordability gap directly.`;
    } else {
      summaryEl.textContent = `Below both private shared rentals (gap: ${fmtUsd(gapShared)}/mo) and commercial PBSA ($115/mo). Students at this budget depend on public dormitories ($25/mo) or Social Registry fee waivers.`;
    }

    const tiers = [
      { name: "Tashkent State Dorm ($25)", cost: sim.publicFee },
      { name: "Licensed Tashkent PBSA ($115)", cost: sim.pbsaFee },
      { name: "Tashkent Shared + 1 BHM Voucher ($164)", cost: sim.privateWithSubsidy },
      { name: "Tashkent Shared 1-Room Flat ($200)", cost: sim.privateShared },
      { name: "Ankara Shared 1+1 Benchmark ($158)", cost: 158 },
      { name: "Tashkent Solo 1-Room Flat ($400)", cost: sim.soloRent },
    ];

    document.getElementById("out-tier-list").innerHTML = tiers
      .map((t) => {
        const ok = sim.budgetUsd >= t.cost;
        return `
        <div class="tier-item ${ok ? "is-affordable" : ""}">
          <span>${t.name}</span>
          <span class="tier-status">${ok ? "Within budget" : `-${fmtUsd(t.cost - sim.budgetUsd)}`}</span>
        </div>`;
      })
      .join("");
  }

  function renderSources(data, filter) {
    const list = document.getElementById("sources-list");
    const rows = data.sources_registry.filter((s) => {
      if (filter === "uz") return UZ_SOURCE_IDS.has(s.id);
      if (filter === "tr") return !UZ_SOURCE_IDS.has(s.id);
      return true;
    });

    list.innerHTML = rows
      .map(
        (s) => `
      <div class="source-row">
        <div class="source-top">
          <a class="source-name" href="${s.url}" target="_blank" rel="noopener noreferrer">${s.name}</a>
          <span class="source-year">${s.year}</span>
        </div>
        <p class="source-scope">${s.scope}</p>
      </div>`
      )
      .join("");
  }

  function bindEvents(data) {
    // Chart metric tabs
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeMetric = btn.dataset.metric;
        document.querySelectorAll(".tab-btn").forEach((b) => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-selected", String(on));
        });
        renderMainChart(activeMetric, data);
      });
    });

    // Policy simulator sliders & presets
    const sCov = document.getElementById("slider-coverage");
    const sPbsa = document.getElementById("slider-pbsa");
    const sBud = document.getElementById("slider-budget");
    const vCov = document.getElementById("val-coverage");
    const vPbsa = document.getElementById("val-pbsa");
    const vBud = document.getElementById("val-budget");

    const updateSim = (clearPresets = false) => {
      const cov = parseFloat(sCov.value);
      const pbsa = parseInt(sPbsa.value, 10);
      const bud = parseFloat(sBud.value);
      vCov.textContent = `${cov.toFixed(1)}%`;
      vPbsa.textContent = `${fmtInt(pbsa)} beds`;
      vBud.textContent = `${fmtUsd(bud)} / mo`;
      if (clearPresets) {
        document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("is-selected"));
      }
      renderSimulatorOutputs(simulatePolicy(data, cov, pbsa, bud));
    };

    [sCov, sPbsa, sBud].forEach((el) => el.addEventListener("input", () => updateSim(true)));

    const presetMap = {
      baseline: { cov: 18.6, pbsa: 0 },
      kyk_national: { cov: 24.6, pbsa: 0 },
      hybrid_kyk_pbsa: { cov: 24.6, pbsa: 15000 },
      eskisehir_plus_pbsa: { cov: 26.0, pbsa: 25000 },
    };

    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cfg = presetMap[btn.dataset.preset];
        if (!cfg) return;
        sCov.value = String(cfg.cov);
        sPbsa.value = String(cfg.pbsa);
        document.querySelectorAll(".preset-btn").forEach((b) => b.classList.toggle("is-selected", b === btn));
        updateSim(false);
      });
    });

    updateSim(false);

    // Sources filter
    document.querySelectorAll(".filter-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".filter-btn").forEach((b) => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", String(on));
        });
        renderSources(data, btn.dataset.filter);
      });
    });
  }

  async function init() {
    try {
      dataset = await loadAnalysisData();
      renderKpiStrip(dataset);
      renderCityTable(dataset);
      renderMainChart(activeMetric, dataset);
      renderSources(dataset, "all");
      bindEvents(dataset);
    } catch (err) {
      const strip = document.getElementById("kpi-strip");
      strip.innerHTML = `<p class="loading-note">Unable to load housing dataset (${err.message}). Run scripts/analyze.py and reload.</p>`;
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
