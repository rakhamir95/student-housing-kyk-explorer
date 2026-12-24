(() => {
  "use strict";

  const COLORS = {
    petrol: "#164e63",
    petrolSoft: "#5b8fa6",
    teal: "#0f6b67",
    ochre: "#b85314",
    ochreSoft: "#e6ab7c",
    ink: "#171717",
    ink2: "#525252",
    ink3: "#737373",
    grid: "rgba(0, 0, 0, 0.07)",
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

  const CITY_CODE = {
    tashkent: "TAS",
    istanbul: "IST",
    ankara: "ANK",
    izmir: "IZM",
    eskisehir: "ESK",
  };

  const PRESETS = {
    baseline: { cov: 18.6, pbsa: 0 },
    kyk_national: { cov: 24.6, pbsa: 0 },
    hybrid_kyk_pbsa: { cov: 24.6, pbsa: 15000 },
    eskisehir_plus_pbsa: { cov: 26.0, pbsa: 25000 },
  };

  const state = {
    data: null,
    metric: "coverage",
    selectedCityId: "tashkent",
    sortKey: "dorm_coverage_pct",
    sortDir: "desc",
    srcFilter: "all",
    srcQuery: "",
    sim: { cov: 24.6, pbsa: 15000, budget: 160 },
  };

  const fmtInt = (n) => Math.round(n).toLocaleString("en-US");
  const fmtUsd = (n, d = 0) =>
    "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function loadData() {
    if (window.location.protocol.startsWith("http")) {
      try {
        const res = await fetch("./data/analysis_output.json", { cache: "no-store" });
        if (res.ok) return await res.json();
      } catch (_err) {
        // Fallback cleanly to generated script bundle
      }
    }
    if (window.HOUSING_ANALYSIS) return window.HOUSING_ANALYSIS;
    throw new Error("Could not load housing dataset.");
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2600);
  }

  function showTooltip(event, html) {
    const tip = document.getElementById("chart-tooltip");
    tip.innerHTML = html;
    tip.hidden = false;
    positionTooltip(event);
  }

  function positionTooltip(event) {
    const tip = document.getElementById("chart-tooltip");
    if (tip.hidden) return;
    const pad = 12;
    const rect = tip.getBoundingClientRect();
    let x = event.clientX + 14;
    let y = event.clientY - rect.height - 10;
    if (x + rect.width > window.innerWidth - pad) x = event.clientX - rect.width - 14;
    if (y < pad) y = event.clientY + 16;
    tip.style.left = `${Math.max(pad, x)}px`;
    tip.style.top = `${Math.max(pad, y)}px`;
  }

  function hideTooltip() {
    document.getElementById("chart-tooltip").hidden = true;
  }

  function updateSegmentedIndicator() {
    const seg = document.getElementById("metric-segmented");
    const ind = document.getElementById("metric-indicator");
    const active = seg?.querySelector(".segmented-btn.is-active");
    if (!seg || !ind || !active) return;
    const sr = seg.getBoundingClientRect();
    const ar = active.getBoundingClientRect();
    ind.style.width = `${ar.width}px`;
    ind.style.transform = `translateX(${ar.left - sr.left - 3}px)`;
  }

  function selectCity(id) {
    state.selectedCityId = id;
    renderChart();
    renderTable();
    renderCityDetail();
  }

  /* KPI Strip */
  function renderKpis() {
    const tr = state.data.national_benchmarks.turkiye;
    const uz = state.data.national_benchmarks.uzbekistan;
    const tsh = state.data.cities.find((c) => c.id === "tashkent");
    const esk = state.data.cities.find((c) => c.id === "eskisehir");

    const items = [
      {
        label: "Türkiye KYK national",
        dot: COLORS.teal,
        value: `${tr.dorm_coverage_pct.toFixed(1)}%`,
        sub: `${fmtInt(tr.public_dorm_beds)} beds across 4.05M campus`,
      },
      {
        label: "Tashkent dorm coverage",
        dot: COLORS.ochre,
        value: `${tsh.dorm_coverage_pct.toFixed(1)}%`,
        sub: `~52k beds · 9.0% of all 579k enrolled`,
      },
      {
        label: "Tashkent 1-room / pay",
        dot: COLORS.ochre,
        value: `${tsh.rent_1br_to_wage_pct.toFixed(0)}%`,
        sub: `$400 rent vs. $400 pay (Eskişehir ${esk.rent_1br_to_wage_pct.toFixed(0)}%)`,
      },
      {
        label: "KYK fee + meal credit",
        dot: COLORS.petrol,
        value: `$${tr.dorm_fee_min_usd.toFixed(0)}–$${tr.dorm_fee_max_usd.toFixed(0)}`,
        sub: `+$${tr.meal_subsidy_monthly_usd.toFixed(0)}/mo food (vs. $${uz.rent_subsidy_tashkent_usd.toFixed(0)} UZB voucher)`,
      },
    ];

    document.getElementById("kpi-row").innerHTML = items
      .map(
        (k) => `
      <div class="kpi-item">
        <span class="kpi-label"><i class="kpi-dot" style="background:${k.dot}"></i>${k.label}</span>
        <span class="kpi-value">${k.value}</span>
        <span class="kpi-sub">${k.sub}</span>
      </div>`
      )
      .join("");
  }

  /* Interactive Vector SVG Chart */
  function renderChart() {
    const trNat = state.data.national_benchmarks.turkiye.dorm_coverage_pct;
    const uzNat = state.data.national_benchmarks.uzbekistan.dorm_coverage_pct;
    const m = state.metric;

    let title = "Public dormitory coverage";
    let subtitle = "Public beds as % of face-to-face campus students";
    let finding = `<strong>Megacity compression hits both countries.</strong> Türkiye reaches ${trNat.toFixed(1)}% nationally and 26.0% in Eskişehir, yet drops to 4.9% in Istanbul. Tashkent sits at ~18.6% of full-time students (9.0% of all 579,000 enrolled), leaving ~62,677 non-family students outside university dorms.`;
    let sourceNote = "YÖK · GSB · stat.uz · MHOSI (2025–26)";
    let maxVal = 35;
    let ticks = [0, 7, 14, 21, 28, 35];
    let unit = "%";
    let dual = false;
    let refLines = [];
    let sorted = [];
    let legend = "";

    if (m === "coverage") {
      sorted = [...state.data.cities].sort((a, b) => b.dorm_coverage_pct - a.dorm_coverage_pct);
      refLines = [
        { val: uzNat, label: `UZ ${uzNat.toFixed(1)}%`, color: COLORS.ink3, anchor: "end", dx: -5 },
        { val: trNat, label: `KYK ${trNat.toFixed(1)}%`, color: COLORS.teal, anchor: "start", dx: 5 },
      ];
      legend = `
        <span class="legend-item"><i class="dot dot-ochre"></i>Tashkent</span>
        <span class="legend-item"><i class="dot dot-petrol"></i>Turkish cities</span>
        <span class="legend-item"><i class="dot dot-teal"></i>KYK national (${trNat.toFixed(1)}%)</span>
      `;
    } else if (m === "rent_usd") {
      title = "Monthly private rent in USD";
      subtitle = "Median 1-room / 1+1 flat vs. 2-way shared split (Dec 2026 FX)";
      finding = `<strong>Tashkent's $400 1-room median exceeds three of four Turkish cities.</strong> Only Istanbul ($501) sits higher in USD. Izmir ($355), Ankara ($316), and Eskişehir ($241) offer cheaper 1+1 flats alongside higher nominal entry wages ($549 net minimum wage).`;
      sourceNote = "IMRI 2026 · Endeksa/BETAM × 55 m² (51.15 TRY/USD)";
      maxVal = 560;
      ticks = [0, 100, 200, 300, 400, 500];
      unit = "$";
      dual = true;
      sorted = [...state.data.cities].sort((a, b) => b.rent_1br_usd - a.rent_1br_usd);
      legend = `
        <span class="legend-item"><i class="dot dot-petrol"></i>1-room / 1+1 flat</span>
        <span class="legend-item"><i class="dot dot-petrol-soft"></i>Shared (2-way)</span>
        <span class="legend-item"><i class="dot dot-ochre"></i>Tashkent</span>
      `;
    } else {
      title = "Rent-to-entry-wage burden";
      subtitle = "Share of $549 net minimum wage (TR) or $400 entry graduate pay (UZ)";
      finding = `<strong>Solo renting takes 100% of an entry graduate salary in Tashkent</strong> and 91% in Istanbul. Even a 2-way shared flat consumes 50% of entry pay in Tashkent, compared with 29% in Ankara and 22% in Eskişehir (below the 30% housing stress line).`;
      sourceNote = "Using $400 entry pay for Tashkent ($112 min. wage yields 357%)";
      maxVal = 115;
      ticks = [0, 25, 50, 75, 100];
      unit = "%";
      dual = true;
      sorted = [...state.data.cities].sort((a, b) => b.rent_1br_to_wage_pct - a.rent_1br_to_wage_pct);
      refLines = [{ val: 30, label: "30% stress threshold", color: COLORS.teal, anchor: "start", dx: 5 }];
      legend = `
        <span class="legend-item"><i class="dot dot-petrol"></i>Solo 1-room / 1+1</span>
        <span class="legend-item"><i class="dot dot-petrol-soft"></i>Shared 2-way</span>
        <span class="legend-item"><i class="dot dot-ochre"></i>Tashkent</span>
      `;
    }

    document.getElementById("chart-title").textContent = title;
    document.getElementById("chart-subtitle").textContent = subtitle;
    document.getElementById("dynamic-finding").innerHTML = finding;
    document.getElementById("chart-legend").innerHTML = legend;
    document.getElementById("chart-source-note").textContent = sourceNote;

    const W = 680;
    const padL = 86;
    const padR = 56;
    const padT = 24;
    const padB = 24;
    const rowH = dual ? 46 : 40;
    const plotW = W - padL - padR;
    const H = padT + sorted.length * rowH + padB;
    const sx = (v) => padL + (Math.min(v, maxVal) / maxVal) * plotW;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${escapeHtml(title)}">`;
    ticks.forEach((val) => {
      const x = sx(val);
      svg += `<line x1="${x.toFixed(1)}" y1="${padT - 4}" x2="${x.toFixed(1)}" y2="${H - padB}" stroke="${COLORS.grid}" stroke-width="1"/>`;
      svg += `<text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="${COLORS.ink3}" font-variant-numeric="tabular-nums">${unit === "$" ? `$${val}` : `${val}%`}</text>`;
    });

    refLines.forEach((r) => {
      const x = sx(r.val);
      svg += `<line x1="${x.toFixed(1)}" y1="${padT - 4}" x2="${x.toFixed(1)}" y2="${H - padB}" stroke="${r.color}" stroke-width="1.25" stroke-dasharray="4 3"/>`;
      svg += `<text x="${(x + r.dx).toFixed(1)}" y="${padT - 9}" text-anchor="${r.anchor}" font-size="10.8" font-weight="500" fill="${r.color}">${escapeHtml(r.label)}</text>`;
    });

    sorted.forEach((c, i) => {
      const y = padT + i * rowH;
      const sel = c.id === state.selectedCityId;
      const mainCol = c.is_focus ? COLORS.ochre : COLORS.petrol;
      const secCol = c.is_focus ? COLORS.ochreSoft : COLORS.petrolSoft;
      const halo = sel ? "#eaeae9" : "#f5f5f4";

      svg += `<g class="chart-bar-row ${sel ? "is-selected" : ""}" data-chart-city="${c.id}" tabindex="0" role="button" aria-label="Inspect ${escapeHtml(c.name)}">`;
      svg += `<rect class="bar-hit-bg" x="0" y="${y + 1}" width="${W}" height="${rowH - 2}" rx="6" fill="transparent"/>`;
      svg += `<text x="${padL - 12}" y="${y + rowH / 2 + 4}" text-anchor="end" font-size="12.5" font-weight="${c.is_focus || sel ? "600" : "500"}" fill="${c.is_focus ? COLORS.ochre : COLORS.ink}">${escapeHtml(c.name)}</text>`;

      if (!dual) {
        const v = c.dorm_coverage_pct;
        const bw = Math.max(4, sx(v) - padL);
        svg += `<rect x="${padL}" y="${y + 10}" width="${bw.toFixed(1)}" height="20" rx="5" fill="${mainCol}"/>`;
        svg += `<text x="${(padL + bw + 8).toFixed(1)}" y="${y + 24}" font-size="11.8" font-weight="600" fill="${c.is_focus ? COLORS.ochre : COLORS.ink}" font-variant-numeric="tabular-nums" style="paint-order:stroke;stroke:${halo};stroke-width:4px;stroke-linejoin:round">${v.toFixed(1)}%</text>`;
      } else {
        const v1 = m === "rent_usd" ? c.rent_1br_usd : c.rent_1br_to_wage_pct;
        const v2 = m === "rent_usd" ? c.rent_shared_usd : c.rent_shared_to_wage_pct;
        const bw1 = Math.max(4, sx(v1) - padL);
        const bw2 = Math.max(4, sx(v2) - padL);
        const l1 = unit === "$" ? fmtUsd(v1) : `${v1.toFixed(1)}%`;
        const l2 = unit === "$" ? fmtUsd(v2) : `${v2.toFixed(1)}%`;

        svg += `<rect x="${padL}" y="${y + 7}" width="${bw1.toFixed(1)}" height="14" rx="4" fill="${mainCol}"/>`;
        svg += `<text x="${(padL + bw1 + 8).toFixed(1)}" y="${y + 18}" font-size="11.5" font-weight="600" fill="${c.is_focus ? COLORS.ochre : COLORS.ink}" font-variant-numeric="tabular-nums" style="paint-order:stroke;stroke:${halo};stroke-width:4px;stroke-linejoin:round">${l1}</text>`;
        svg += `<rect x="${padL}" y="${y + 25}" width="${bw2.toFixed(1)}" height="12" rx="3.5" fill="${secCol}"/>`;
        svg += `<text x="${(padL + bw2 + 8).toFixed(1)}" y="${y + 35}" font-size="11" font-weight="500" fill="${COLORS.ink2}" font-variant-numeric="tabular-nums" style="paint-order:stroke;stroke:${halo};stroke-width:4px;stroke-linejoin:round">${l2}</text>`;
      }
      svg += `</g>`;
    });

    svg += `</svg>`;
    const wrap = document.getElementById("chart-svg-wrap");
    wrap.innerHTML = svg;

    wrap.querySelectorAll("[data-chart-city]").forEach((row) => {
      const id = row.dataset.chartCity;
      const c = state.data.cities.find((x) => x.id === id);
      row.addEventListener("click", () => selectCity(id));
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectCity(id); }
      });
      row.addEventListener("mouseenter", (e) => {
        if (!c) return;
        const text =
          m === "coverage"
            ? `<strong>${escapeHtml(c.name)}</strong><br>${c.dorm_coverage_pct.toFixed(1)}% (${fmtInt(c.public_dorm_beds)} / ${fmtInt(c.campus_students)})`
            : m === "rent_usd"
            ? `<strong>${escapeHtml(c.name)}</strong><br>1-room: ${fmtUsd(c.rent_1br_usd)} · Shared: ${fmtUsd(c.rent_shared_usd)}`
            : `<strong>${escapeHtml(c.name)}</strong><br>1-room: ${c.rent_1br_to_wage_pct.toFixed(1)}% · Shared: ${c.rent_shared_to_wage_pct.toFixed(1)}%`;
        showTooltip(e, text);
      });
      row.addEventListener("mousemove", positionTooltip);
      row.addEventListener("mouseleave", hideTooltip);
    });
  }

  /* Dataset Table + Inline Detail Strip */
  function coverageRingSvg(pct, color) {
    const r = 6.5;
    const circ = 2 * Math.PI * r;
    const filled = Math.min(1, Math.max(0, pct) / 35) * circ;
    return `<svg width="16" height="16" viewBox="0 0 18 18" aria-hidden="true">
      <circle cx="9" cy="9" r="${r}" fill="none" stroke="rgba(0,0,0,0.09)" stroke-width="2.2"/>
      <circle cx="9" cy="9" r="${r}" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round"
        stroke-dasharray="${filled.toFixed(2)} ${circ.toFixed(2)}" transform="rotate(-90 9 9)"/>
    </svg>`;
  }

  function renderTable() {
    const dir = state.sortDir === "asc" ? 1 : -1;
    const rows = [...state.data.cities].sort((a, b) =>
      state.sortKey === "name" ? a.name.localeCompare(b.name) * dir : (a[state.sortKey] - b[state.sortKey]) * dir
    );

    document.querySelectorAll(".sort-btn").forEach((btn) => {
      const on = btn.dataset.sort === state.sortKey;
      btn.classList.toggle("is-sorted", on);
      const old = btn.querySelector(".sort-arrow");
      if (old) old.remove();
      if (on) btn.insertAdjacentHTML("beforeend", `<span class="sort-arrow">${state.sortDir === "asc" ? "↑" : "↓"}</span>`);
    });

    const tbody = document.getElementById("city-table-body");
    tbody.innerHTML = rows
      .map((c) => {
        const sel = c.id === state.selectedCityId;
        const ringCol = c.is_focus ? COLORS.ochre : c.dorm_coverage_pct >= 20 ? COLORS.teal : COLORS.petrol;
        const bCls = c.rent_1br_to_wage_pct >= 85 ? "is-high" : c.rent_1br_to_wage_pct <= 50 ? "is-low" : "";
        const est = (s) => (s !== "Official" ? `<span class="est-mark" title="${escapeHtml(s)}">*</span>` : "");
        const feeText = c.is_focus
          ? `~$25/mo (300k UZS)`
          : `$${c.dorm_fee_min_usd.toFixed(0)}–$${c.dorm_fee_max_usd.toFixed(0)} + meals`;

        return `
        <tr class="${c.is_focus ? "is-focus" : ""} ${sel ? "is-selected" : ""}" data-row-city="${c.id}">
          <td>
            <div class="city-cell">
              <span class="city-code ${c.is_focus ? "is-focus" : ""}">${CITY_CODE[c.id]}</span>
              <span class="city-name">${escapeHtml(c.name)}</span>
              <span class="city-cc">${c.is_focus ? "UZ" : "TR"}</span>
            </div>
          </td>
          <td class="num">${fmtInt(c.campus_students)}${est(c.campus_students_status)}</td>
          <td class="num">${fmtInt(c.public_dorm_beds)}${est(c.public_dorm_beds_status)}</td>
          <td class="num"><span class="coverage-ring-cell">${coverageRingSvg(c.dorm_coverage_pct, ringCol)}${c.dorm_coverage_pct.toFixed(1)}%</span></td>
          <td class="num">${fmtUsd(c.rent_1br_usd)}${c.rent_1br_status.includes("Derived") ? `<span class="est-mark">*</span>` : ""}</td>
          <td class="num">${fmtUsd(c.rent_shared_usd)}</td>
          <td class="num">${fmtUsd(c.entry_wage_usd)}</td>
          <td class="num"><span class="burden-pill ${bCls}">${c.rent_1br_to_wage_pct.toFixed(1)}%</span></td>
          <td class="fee-col">${feeText}</td>
        </tr>`;
      })
      .join("");

    tbody.querySelectorAll("[data-row-city]").forEach((tr) => {
      tr.addEventListener("click", () => selectCity(tr.dataset.rowCity));
    });
  }

  function renderCityDetail() {
    const c = state.data.cities.find((x) => x.id === state.selectedCityId) || state.data.cities[0];
    const srcMap = new Map(state.data.sources_registry.map((s) => [s.id, s]));
    const sources = c.source_ids.map((id) => srcMap.get(id)).filter(Boolean).slice(0, 5);

    const kvs = [
      ["Local 1-room rent", `${fmtInt(c.rent_1br_local)} ${c.currency}`],
      ["Shared % of entry pay", `${c.rent_shared_to_wage_pct.toFixed(1)}%`],
      ["Coverage (all enrolled)", `${c.dorm_coverage_total_enrolled_pct.toFixed(1)}%`],
      c.is_focus
        ? ["Est. unmet bed deficit", `${fmtInt(c.unmet_bed_deficit_est)} students`]
        : ["KYK meal credit", `~$${state.data.national_benchmarks.turkiye.meal_subsidy_monthly_usd.toFixed(0)} / mo`],
      ["Campus denominator basis", c.campus_students_status],
      ["Dorm bed status", c.public_dorm_beds_status],
    ];

    document.getElementById("city-detail-strip").innerHTML = `
      <div>
        <div class="detail-head">
          <h4>${escapeHtml(c.name)}, ${escapeHtml(c.country)}</h4>
          <span class="detail-badge ${c.is_focus ? "is-focus" : ""}">${c.is_focus ? "Focus city" : "Benchmark"}</span>
        </div>
        <p class="detail-summary">${escapeHtml(c.policy_context)}</p>
        <div class="detail-sources">
          ${sources
            .map(
              (s) =>
                `<a class="detail-src-pill" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(s.name.split(":")[0].split(" (")[0])}</a>`
            )
            .join("")}
        </div>
      </div>
      <div class="detail-kv-grid">
        ${kvs.map(([k, v]) => `<div class="detail-kv"><span>${escapeHtml(k)}</span><strong>${escapeHtml(v)}</strong></div>`).join("")}
      </div>
    `;
  }

  /* Policy Simulator */
  function computeSimulation(targetPct, pbsaBeds, budgetUsd) {
    const tsh = state.data.cities.find((c) => c.id === "tashkent");
    const cnst = state.data.metadata.methodology_constants;
    const campusStudents = tsh.campus_students;
    const currentPublic = tsh.public_dorm_beds;
    const nonFamilyNeed = Math.round(campusStudents * cnst.uzbekistan_non_family_housing_share);
    const publicFee = tsh.dorm_fee_mid_usd;
    const pbsaFee = Number(cnst.tashkent_pbsa_monthly_usd);
    const privateShared = tsh.rent_shared_usd;
    const entryWage = tsh.entry_wage_usd;
    const subsidyUsd = tsh.rent_subsidy_usd;

    const baselineUnmet = Math.max(0, nonFamilyNeed - currentPublic);
    const baselineCost = (currentPublic * publicFee + baselineUnmet * privateShared) / nonFamilyNeed;
    const baselineBurden = (baselineCost / entryWage) * 100;

    const baselineCov = (currentPublic / campusStudents) * 100;
    const targetPublicBeds =
      targetPct <= Math.round(baselineCov * 10) / 10 + 1e-9
        ? currentPublic
        : Math.max(currentPublic, Math.round(campusStudents * (targetPct / 100)));
    const newPublicRequired = Math.max(0, targetPublicBeds - currentPublic);

    const publicOccupied = Math.min(nonFamilyNeed, targetPublicBeds);
    const rem = Math.max(0, nonFamilyNeed - publicOccupied);
    const pbsaOccupied = Math.min(rem, Math.max(0, Math.round(pbsaBeds)));
    const unmetDeficit = Math.max(0, rem - pbsaOccupied);
    const totalManaged = publicOccupied + pbsaOccupied;

    const scenarioCost = (publicOccupied * publicFee + pbsaOccupied * pbsaFee + unmetDeficit * privateShared) / nonFamilyNeed;
    const scenarioBurden = (scenarioCost / entryWage) * 100;
    const monthlySave = baselineCost - scenarioCost;

    return {
      nonFamilyNeed,
      baselineUnmet,
      newPublicRequired,
      publicOccupied,
      pbsaOccupied,
      totalManaged,
      unmetDeficit,
      managedNeedCov: (totalManaged / nonFamilyNeed) * 100,
      totalCampusCov: ((targetPublicBeds + pbsaBeds) / campusStudents) * 100,
      deficitCutPct: baselineUnmet > 0 ? ((baselineUnmet - unmetDeficit) / baselineUnmet) * 100 : 0,
      scenarioCost,
      scenarioBurden,
      monthlySave,
      annualSave: Math.round(monthlySave * 10),
      burdenReliefPp: baselineBurden - scenarioBurden,
      publicFee,
      pbsaFee,
      privateShared,
      privateWithSubsidy: Math.max(0, privateShared - subsidyUsd),
      soloRent: tsh.rent_1br_usd,
    };
  }

  function updateSliderTracks() {
    [
      ["slider-coverage", COLORS.petrol],
      ["slider-pbsa", COLORS.teal],
      ["slider-budget", COLORS.ochre],
    ].forEach(([id, col]) => {
      const el = document.getElementById(id);
      const pct = ((Number(el.value) - Number(el.min)) / (Number(el.max) - Number(el.min))) * 100;
      el.style.background = `linear-gradient(to right, ${col} ${pct}%, rgba(0,0,0,0.11) ${pct}%)`;
    });
  }

  function renderSimulator() {
    const { cov, pbsa, budget } = state.sim;
    document.getElementById("val-coverage").textContent = `${cov.toFixed(1)}%`;
    document.getElementById("val-pbsa").textContent = fmtInt(pbsa);
    document.getElementById("val-budget").textContent = fmtUsd(budget);
    updateSliderTracks();

    const s = computeSimulation(cov, pbsa, budget);

    const kpis = [
      { label: "Unmet bed deficit", dot: COLORS.ochre, value: fmtInt(s.unmetDeficit), sub: s.deficitCutPct > 0.05 ? `${s.deficitCutPct.toFixed(1)}% below baseline` : "Baseline unmet count" },
      { label: "New public beds", dot: COLORS.petrol, value: fmtInt(s.newPublicRequired), sub: `${fmtInt(s.totalManaged)} managed beds total` },
      { label: "Avg. monthly cost", dot: COLORS.teal, value: fmtUsd(s.scenarioCost, 1), sub: s.monthlySave > 0.05 ? `−${fmtUsd(s.monthlySave, 1)}/mo (−${s.burdenReliefPp.toFixed(1)} pp)` : `${s.scenarioBurden.toFixed(1)}% of $400 pay` },
      { label: "Need covered", dot: COLORS.ink3, value: `${s.managedNeedCov.toFixed(1)}%`, sub: s.annualSave > 0 ? `${fmtUsd(s.annualSave)} saved / 10 mo` : "No change vs baseline" },
    ];
    document.getElementById("sim-kpi-row").innerHTML = kpis
      .map(
        (k) => `<div class="kpi-item"><span class="kpi-label"><i class="kpi-dot" style="background:${k.dot}"></i>${k.label}</span><span class="kpi-value">${k.value}</span><span class="kpi-sub">${k.sub}</span></div>`
      )
      .join("");

    document.getElementById("out-campus-cov").textContent = `${s.totalCampusCov.toFixed(1)}% of full-time students`;

    const total = s.nonFamilyNeed;
    const pPub = (s.publicOccupied / total) * 100;
    const pPbsa = (s.pbsaOccupied / total) * 100;
    const pUnmet = Math.max(0, 100 - pPub - pPbsa);
    const barW = 700;
    const wPub = (pPub / 100) * barW;
    const wPbsa = (pPbsa / 100) * barW;
    const wUnmet = Math.max(0, barW - wPub - wPbsa);

    document.getElementById("sim-alloc-bar").innerHTML = `
      <svg viewBox="0 0 ${barW} 44" role="img" aria-label="Public ${pPub.toFixed(1)}%, PBSA ${pPbsa.toFixed(1)}%, Unmet ${pUnmet.toFixed(1)}%">
        <clipPath id="allocClip"><rect x="0" y="3" width="${barW}" height="38" rx="8"/></clipPath>
        <g clip-path="url(#allocClip)">
          <rect x="0" y="3" width="${wPub.toFixed(1)}" height="38" fill="${COLORS.petrol}"/>
          <rect x="${wPub.toFixed(1)}" y="3" width="${wPbsa.toFixed(1)}" height="38" fill="${COLORS.teal}"/>
          <rect x="${(wPub + wPbsa).toFixed(1)}" y="3" width="${wUnmet.toFixed(1)}" height="38" fill="${COLORS.ochreSoft}"/>
        </g>
        ${pPub >= 12 ? `<text x="${(wPub / 2).toFixed(1)}" y="26" text-anchor="middle" fill="#ffffff" font-size="12.5" font-weight="600" font-variant-numeric="tabular-nums">${(s.publicOccupied / 1000).toFixed(1)}k · ${pPub.toFixed(0)}%</text>` : ""}
        ${pPbsa >= 9 ? `<text x="${(wPub + wPbsa / 2).toFixed(1)}" y="26" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="600" font-variant-numeric="tabular-nums">${(s.pbsaOccupied / 1000).toFixed(1)}k</text>` : ""}
        ${pUnmet >= 12 ? `<text x="${(wPub + wPbsa + wUnmet / 2).toFixed(1)}" y="26" text-anchor="middle" fill="${COLORS.ink}" font-size="12.5" font-weight="600" font-variant-numeric="tabular-nums">${(s.unmetDeficit / 1000).toFixed(1)}k · ${pUnmet.toFixed(0)}%</text>` : ""}
      </svg>
    `;

    const scenarios = [
      { label: "Baseline", val: computeSimulation(18.6, 0, budget).scenarioCost, col: COLORS.ink3 },
      { label: "KYK 24.6%", val: computeSimulation(24.6, 0, budget).scenarioCost, col: COLORS.petrol },
      { label: "Hybrid +15k", val: computeSimulation(24.6, 15000, budget).scenarioCost, col: COLORS.teal },
      { label: "Your model", val: s.scenarioCost, col: COLORS.ochre },
    ];
    const maxCost = 140;
    let cmpSvg = `<svg viewBox="0 0 320 162" role="img" aria-label="Weighted monthly cost across scenarios">`;
    scenarios.forEach((sc, i) => {
      const y = 12 + i * 37;
      const bw = Math.max(4, (Math.min(sc.val, maxCost) / maxCost) * 184);
      cmpSvg += `<text x="76" y="${y + 18}" text-anchor="end" font-size="11.5" font-weight="${i === 3 ? "600" : "500"}" fill="${i === 3 ? COLORS.ink : COLORS.ink2}">${sc.label}</text>`;
      cmpSvg += `<rect x="84" y="${y + 5}" width="184" height="18" rx="4" fill="rgba(0,0,0,0.045)"/>`;
      cmpSvg += `<rect x="84" y="${y + 5}" width="${bw.toFixed(1)}" height="18" rx="4" fill="${sc.col}"/>`;
      cmpSvg += `<text x="${(84 + bw + 7).toFixed(1)}" y="${y + 18}" font-size="11.5" font-weight="600" fill="${i === 3 ? COLORS.ochre : COLORS.ink}" font-variant-numeric="tabular-nums">${fmtUsd(sc.val, 1)}</text>`;
    });
    cmpSvg += `</svg>`;
    document.getElementById("sim-compare-svg").innerHTML = cmpSvg;

    document.getElementById("out-budget-echo").textContent = `${fmtUsd(budget)} / mo`;
    const gap = Math.max(0, s.privateShared - budget);
    const verdict = document.getElementById("out-budget-verdict");
    if (budget >= s.soloRent) verdict.textContent = "Covers every tier in Tashkent, including a median solo 1-room flat ($400/mo).";
    else if (budget >= s.privateShared) verdict.textContent = "Covers shared private housing ($200/mo) and licensed PBSA ($115/mo).";
    else if (budget >= s.pbsaFee) verdict.textContent = `Short ${fmtUsd(gap)}/mo for shared private rent, yet fits licensed PBSA ($115/mo).`;
    else verdict.textContent = `Below both shared (${fmtUsd(gap)} gap) and PBSA. Relies on state dorms ($25/mo).`;

    const tiers = [
      { name: "Tashkent state dorm", cost: s.publicFee },
      { name: "Licensed PBSA bed", cost: s.pbsaFee },
      { name: "Shared + 1 BHM voucher", cost: s.privateWithSubsidy },
      { name: "Ankara shared 1+1", cost: 158 },
      { name: "Tashkent shared 1-room", cost: s.privateShared },
      { name: "Tashkent solo 1-room", cost: s.soloRent },
    ];
    const okIcon = `<svg class="tier-icon-ok" width="14" height="14" viewBox="0 0 256 256" fill="none" aria-hidden="true"><polyline points="216 72 104 184 48 128" stroke="currentColor" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    const noIcon = `<svg class="tier-icon-no" width="14" height="14" viewBox="0 0 256 256" fill="none" aria-hidden="true"><line x1="64" y1="128" x2="192" y2="128" stroke="currentColor" stroke-width="22" stroke-linecap="round"/></svg>`;

    document.getElementById("out-tier-list").innerHTML = tiers
      .map((t) => {
        const ok = budget >= t.cost;
        return `<div class="tier-row ${ok ? "is-ok" : ""}"><span class="tier-name-wrap">${ok ? okIcon : noIcon}<span>${t.name}</span></span><span class="tier-cost">${ok ? fmtUsd(t.cost) : `−${fmtUsd(t.cost - budget)}`}</span></div>`;
      })
      .join("");
  }

  /* Inline Sources Register */
  function renderSources() {
    const q = state.srcQuery.trim().toLowerCase();
    const list = state.data.sources_registry.filter((s) => {
      if (state.srcFilter === "uz" && !UZ_SOURCE_IDS.has(s.id)) return false;
      if (state.srcFilter === "tr" && UZ_SOURCE_IDS.has(s.id)) return false;
      if (!q) return true;
      return s.name.toLowerCase().includes(q) || s.scope.toLowerCase().includes(q) || s.year.toLowerCase().includes(q);
    });
    document.getElementById("sources-count-note").textContent = `${list.length} official statistical, ministerial, and market benchmarks.`;
    document.getElementById("sources-list").innerHTML = list.length
      ? list
          .map(
            (s) => `
          <a class="src-row" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">
            <div class="src-top">
              <span class="src-name">${escapeHtml(s.name)}</span>
              <span class="src-year">${escapeHtml(s.year)}</span>
            </div>
            <span class="src-scope">${escapeHtml(s.scope)}</span>
          </a>`
          )
          .join("")
      : `<div class="src-row"><span class="src-scope">No matching references found.</span></div>`;
  }

  function exportCsv() {
    const headers = ["City", "Country", "Campus_Students", "Public_Dorm_Beds", "Coverage_Pct", "Rent_1BR_USD", "Rent_Shared_USD", "Entry_Wage_USD", "Rent_1BR_to_Wage_Pct"];
    const rows = state.data.cities.map((c) => [`"${c.name}"`, `"${c.country}"`, c.campus_students, c.public_dorm_beds, c.dorm_coverage_pct, c.rent_1br_usd, c.rent_shared_usd, c.entry_wage_usd, c.rent_1br_to_wage_pct]);
    const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "student-housing-five-cities.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast("Exported student-housing-five-cities.csv");
  }

  async function downloadJson() {
    let text = "";
    try {
      const res = await fetch("./data/housing_dataset.json", { cache: "no-store" });
      if (!res.ok) throw new Error("Fetch failed");
      text = await res.text();
    } catch (_err) {
      if (state.data) {
        text = JSON.stringify(state.data, null, 2);
      } else if (window.HOUSING_ANALYSIS) {
        text = JSON.stringify(window.HOUSING_ANALYSIS, null, 2);
      } else {
        showToast("Could not download dataset");
        return;
      }
    }
    const url = URL.createObjectURL(new Blob([text], { type: "application/json;charset=utf-8;" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "student-housing-dataset.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast("Downloaded student-housing-dataset.json");
  }

  function bindJsonDownloads() {
    document.querySelectorAll("[data-download-json]").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.preventDefault();
        downloadJson();
      });
    });
  }

  function bindEvents() {
    document.getElementById("export-csv-btn")?.addEventListener("click", exportCsv);

    document.querySelectorAll("#metric-segmented .segmented-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.metric = btn.dataset.metric;
        document.querySelectorAll("#metric-segmented .segmented-btn").forEach((b) => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-selected", String(on));
        });
        updateSegmentedIndicator();
        renderChart();
      });
    });

    document.querySelectorAll(".sort-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.sort;
        if (state.sortKey === key) state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
        else { state.sortKey = key; state.sortDir = key === "name" ? "asc" : "desc"; }
        renderTable();
      });
    });

    const sCov = document.getElementById("slider-coverage");
    const sPbsa = document.getElementById("slider-pbsa");
    const sBud = document.getElementById("slider-budget");
    const onSlider = () => {
      state.sim = { cov: parseFloat(sCov.value), pbsa: parseInt(sPbsa.value, 10), budget: parseInt(sBud.value, 10) };
      document.querySelectorAll(".preset-chip").forEach((c) => c.classList.remove("is-active"));
      renderSimulator();
    };
    [sCov, sPbsa, sBud].forEach((el) => el.addEventListener("input", onSlider));

    const applyPreset = (id) => {
      const cfg = PRESETS[id];
      if (!cfg) return;
      state.sim.cov = cfg.cov;
      state.sim.pbsa = cfg.pbsa;
      sCov.value = String(cfg.cov);
      sPbsa.value = String(cfg.pbsa);
      document.querySelectorAll(".preset-chip").forEach((c) => c.classList.toggle("is-active", c.dataset.preset === id));
      renderSimulator();
    };
    document.querySelectorAll(".preset-chip").forEach((btn) => btn.addEventListener("click", () => applyPreset(btn.dataset.preset)));
    document.getElementById("sim-reset-btn").addEventListener("click", () => {
      state.sim.budget = 160;
      sBud.value = "160";
      applyPreset("hybrid_kyk_pbsa");
    });

    document.getElementById("sources-search").addEventListener("input", (e) => {
      state.srcQuery = e.target.value;
      renderSources();
    });
    document.querySelectorAll(".filter-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.srcFilter = btn.dataset.srcFilter;
        document.querySelectorAll(".filter-pill").forEach((b) => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-selected", String(on));
        });
        renderSources();
      });
    });

    window.addEventListener("resize", updateSegmentedIndicator);
  }

  async function init() {
    bindJsonDownloads();
    const isExplorer = Boolean(document.getElementById("kpi-row"));
    if (!isExplorer) return;
    try {
      state.data = await loadData();
      renderKpis();
      renderChart();
      renderTable();
      renderCityDetail();
      renderSimulator();
      renderSources();
      bindEvents();
      requestAnimationFrame(updateSegmentedIndicator);
    } catch (err) {
      document.getElementById("kpi-row").innerHTML = `<p style="color:var(--ink-2)">Unable to load dataset: ${escapeHtml(err.message)}</p>`;
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
