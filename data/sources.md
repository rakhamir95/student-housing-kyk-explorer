# Data Sources, Provenance, and Estimation Methodology

**Project:** Student Housing & KYK Policy Explorer: Tashkent vs. Turkish University Cities  
**Author:** Amirbek Raxmatillayev (Tashkent, Uzbekistan)  
**Data Cutoff:** December 2026

Every statistic in `data/housing_dataset.json`, the web dashboard (`index.html`), and the 2-page brief (`Tashkent_Turkiye_Student_Housing_Brief.pdf`) traces to an official statistical release, ministry briefing, legal decree, or public real-estate index. Where a city-level breakdown is not published as a single official line item (such as campus-only enrollment excluding distance learners, or standardized 1+1 student flat rents), the table below flags the figure as an **Estimate / Range** and records its exact formula.

---

## 1. Exchange Rates & Core Constants (Mid-December 2026)

| Parameter | Value | Source & Direct Verification Link |
| :--- | :--- | :--- |
| USD / UZS exchange rate | 12,148 UZS = \$1 | Central Bank of Uzbekistan official archive (12,147.71 UZS, Dec 11–12, 2026): https://cbu.uz/en/arkhiv-kursov-valyut/ |
| USD / TRY exchange rate | 51.15 TRY = \$1 | Mid-December 2026 interbank benchmark (51.09–51.20 TRY range; CBRT portal): https://www.tcmb.gov.tr/ |
| Standardized Turkish 1+1 area | 55 m² (gross) | Applied uniformly to Endeksa / BETAM city-average TRY/m² indices for comparable student 1+1 estimates |
| Shared student rent factor | 50% of 1-room / 1+1 | Represents two students splitting one 1-room or 1+1 unit (per-student share) |
| Tashkent non-family housing share | 41.0% of full-time students | Derived from Legislative Chamber / MHOSI briefing showing 59% of full-time students live with parents or relatives: https://www.gazeta.uz/ru/2026/08/20/students-uzb/ |
| Tashkent private PBSA monthly cost | \$115 / month (~1.40M UZS) | Calibrated to published Tashkent private student residence rates (1.3M–1.6M UZS/month, 2025–2026) |

---

## 2. National Benchmarks

### Türkiye (GSB / KYK & YÖK)
- **Face-to-face (`örgün`) university students:** **4,053,042** (2025–2026, excluding open and distance education). Status: **Official**. Source: Council of Higher Education (YÖK Statistics Portal): https://istatistik.yok.gov.tr/
- **Public dormitory capacity (KYK):** **996,306 beds** across 81 provinces (2025–2026 matched official count per GoFor 2027 GSB Budget Brief PDF: https://go-for.org/wp-content/uploads/2026/11/Genclik-ve-Spor-Bakanligi-2027-Butcesi-Hakkinda-Bilgi-Notu.pdf; GSB 2026–2027 press release citing ~1 million total capacity: https://gsb.gov.tr/tr/haber-detay/277648-gsb-yurt-basvuru-sonuclari-aciklandi). Status: **Official**.
- **National KYK coverage ratio:** `996,306 / 4,053,042 = 24.6%` of all face-to-face students.
- **KYK monthly fees (Tip 1 to Tip 6):** **750–1,250 TRY/month** (\$15–\$24 USD) under the 2025–2026 official tariff (matching the 2025–2026 YÖK/GSB capacity baseline), raised ~23.3% in September 2026 to **~960–1,590 TRY/month** (\$19–\$31 USD) for 2026–2027 (Hürriyet: https://www.hurriyet.com.tr/egitim/yeni-kyk-ucretleri-belli-oldu-aylik-ucret-1-590-tlye-yukseldi-43292083). KYK residents also receive a **245 TRY/day** nutrition allowance (85 TRY breakfast + 160 TRY dinner, worth ~7,350 TRY or ~\$144/month; Milli Gazete: https://www.milligazete.com.tr/kyk-kahvalti-ve-aksam-yemegi-ucretli-mi-2026-2027-beslenme-destegi-ne-kadar-ogle-yemegi-var-mi-yemek-saatleri-kacta-kimler-ucretsiz-kalabilir).
- **2026 statutory net minimum wage (`Asgari Ücret`):** **28,075.50 TRY/month** (\$549 USD; gross 33,030 TRY). Source: PwC Türkiye Social Security Bulletin: https://www.pwc.com.tr/tr/hizmetlerimiz/insan-yonetimi-ve-organizasyon-danismanligi/sosyal-guvenlik-hizmetleri/bultenler/2025/2026-yili-asgari-ucreti-ve-asgari-ucret-destegi-hk.html

### Uzbekistan (Public OTM & PPP Dormitories)
- **Total enrolled university students (all forms):** **1,535,000** across 215 higher education institutions (98 in Tashkent, 2025–2026). Status: **Official**. Source: UzNews citing National Committee on Statistics (`stat.uz`): https://www.uznews.uz/ru/news/110587
- **Full-time (`kunduzgi`) university students:** **741,483** (48.31% of total enrolled), with **59%** living with parents/relatives (**41%** non-family need) and **152,000+** renting privately. Status: **Official**. Source: Gazeta.uz Legislative Chamber report (Aug 20, 2026): https://www.gazeta.uz/ru/2026/08/20/students-uzb/
- **Public + PPP dormitory beds:** **160,985 beds** across 394 dormitories (mid-2026). Status: **Official**. Source: Ministry of Higher Education, Science and Innovation (`gov.uz`): https://gov.uz/en/edu/news/view/209317 (PPP delivery of 11,000+ beds and 17,000-bed Tashkent pipeline via UzDaily: https://www.uzdaily.uz/en/uzbekistan-delivers-11000-student-dorm-beds-via-ppp/)
- **National coverage (two denominators):** `160,985 / 741,483 = 21.7%` of all full-time students (directly comparable to Türkiye's 24.6% KYK ratio). Official Ministry reporting cites **~58%** coverage because it excludes the ~59% of full-time students living with family.
- **Wages & subsidies (effective Sep 1, 2026):** Presidential Decree UP-115 sets statutory minimum wage (`MROT`) at **1,360,000 UZS** (\$112 USD) and Base Calculation Value (`BHM` / БРВ) at **440,000 UZS** (\$36 USD): https://www.lex.uz/uz/docs/8283680. National average nominal wages (`stat.uz` SIAT portal): https://siat.stat.uz/data/506/?lang=ru. Standard state university dorm fee is **~300,000 UZS/month** (\$25 USD; free for Social Registry households; Gazeta.uz Sep 5, 2025): https://www.gazeta.uz/ru/2025/09/05/students/. Unlicensed PPP eviction case at TSTU (Gazeta.uz Oct 7, 2026): https://www.gazeta.uz/ru/2026/10/07/dorm/

---

## 3. City-Level Estimates, Ranges, and Direct Provenance

| City | Campus Students (Status & Derivation) | Public Dorm Beds (Status & Range) | 1-Room / 1+1 Rent (Status & Derivation) | Entry Wage Denominator |
| :--- | :--- | :--- | :--- | :--- |
| **Tashkent** | **279,700** (*Derived Estimate*, range 265k–295k): 579,000 official enrolled (`stat.uz` 2025–2026) × 48.31% national full-time share | **52,000** (*Reported Estimate*, range 50k–55k): Uzbek press synthesis citing 52,000+ beds in Tashkent public & PPP dorms ([UzOvoz](https://uzovoz.uz/uzbekiston-uk/%D1%82%D0%B0%D0%BB%D0%B0%D0%B1%D0%B0-%D2%9B%D0%B0%D0%B5%D1%80%D0%B4%D0%B0-%D1%8F%D1%88%D0%B0%D1%8F%D0%BF%D1%82%D0%B8-%D1%91%D1%88%D0%BB%D0%B0%D1%80-%D1%83%D1%87%D1%83%D0%BD-%D1%82%D1%83%D1%80%D0%B0/)) | **\$400 / 4.86M UZS** (*Official / Reported*, range \$350–\$500+): IMRI 2026 median 1-room apartment rent ([Realting.uz / IMRI](https://realting.uz/news/one-bedroom-or-two-bedroom-apartment-tashkent)) | **\$400 / 4.86M UZS** (*Market Estimate*, range \$300–\$500 entry graduate pay; statutory MROT is \$112; Tashkent avg salary is \$996) |
| **Istanbul** | **1,193,992** (*Derived Estimate*, range 1.15M–1.22M): 1,399,508 YÖK provincial total minus 205,516 Istanbul Univ. AUZEF open & distance learners ([EBS](https://ebs.istanbul.edu.tr/home/universite)) | **59,000** (*Reported Range*, 35k–59k across ~40 GSB dorms; ministerial plans cite up to 79k; [OdaTV](https://www.odatv.com/guncel/il-il-universite-kyk-yurdu-kontenjanlari-hangi-ilde-ev-ve-yurt-kiralari-ne-kadar-universite-ogrencisinin-barinma-krizi-120113215)) | **25,630 TRY / \$501** (*Derived Estimate*, range 20k–38k TRY): 466 TRY/m² ([Endeksa](https://www.endeksa.com/tr/blog/yazi/istanbulda-kiralar-turkiye-ortalamasini-623-asti) / [BETAM](https://betam.bahcesehir.edu.tr/kategori/ekonomik-arastirmalar/yayinlar/kiralik-konut-piyasasi-gorunumu/)) × 55 m² | **28,075.50 TRY / \$549** (*Official* 2026 net `Asgari Ücret`) |
| **Ankara** | **342,031** (*Derived Estimate*, range 335k–350k): 363,073 YÖK/ATO 2025–2026 total across 21 universities ([Yeni Ankara](https://www.yeniankara.com.tr/ankara/ankarada-363-bin-universiteli-baskentin-kapasitesi-yeterli-mi-192505)) minus 21,042 Ankara Univ. open/distance students | **45,318** (*Reported Range*, 27,693 core district subset to 45,318 full provincial GSB capacity across ~39 dorms; [OdaTV](https://www.odatv.com/guncel/il-il-universite-kyk-yurdu-kontenjanlari-hangi-ilde-ev-ve-yurt-kiralari-ne-kadar-universite-ogrencisinin-barinma-krizi-120113215)) | **16,170 TRY / \$316** (*Derived Estimate*, range 13k–25k TRY): 294 TRY/m² ([BETAM](https://betam.bahcesehir.edu.tr/kategori/ekonomik-arastirmalar/yayinlar/kiralik-konut-piyasasi-gorunumu/)) × 55 m² | **28,075.50 TRY / \$549** (*Official* 2026 net `Asgari Ücret`) |
| **Izmir** | **256,535** (*Official* YÖK 2024–2025 provincial total; no national AÖF headquarters) | **42,386** (*Official* Sep 28, 2026 Izmir GSB/KYK disclosure; [Yeni Asır](https://www.yeniasir.com.tr/izmir/2026/09/28/izmirde-kyk-yurt-kapasitesi-42-bine-yukseldi)) | **18,150 TRY / \$355** (*Derived Estimate*, range 14k–28k TRY): 330 TRY/m² ([BETAM](https://betam.bahcesehir.edu.tr/kategori/ekonomik-arastirmalar/yayinlar/kiralik-konut-piyasasi-gorunumu/)) × 55 m² | **28,075.50 TRY / \$549** (*Official* 2026 net `Asgari Ücret`) |
| **Eskişehir** | **67,500** (*Derived Estimate*, range 65k–70k): Sum of formal enrollments at ESOGÜ, Anadolu Univ., and ESTÜ ([Milli İrade](https://www.milliirade.com/eskisehir-ogrenci-nufusu-2026-guncel-sayilar-ve-analiz)), excluding 1.3M+ AÖF distance learners | **17,522** (*Official* GSB count: 10,479 female, 7,043 male; [Eskişehir.net](https://www.eskisehir.net/eskisehirde-devletin-yurt-kapasitesi-20-bine-dayandi); Sep 2026 range 16,500–18,500) | **12,320 TRY / \$241** (*Derived Estimate*, range 9k–18k TRY): 224 TRY/m² ([Endeksa](https://www.endeksa.com/tr/analiz/turkiye/eskisehir/endeks/kiralik/konut)) × 55 m² | **28,075.50 TRY / \$549** (*Official* 2026 net `Asgari Ücret`) |

---

## 4. Key Data Limitations

1. **Open and extramural enrollment distortion:** Raw university headcounts include distance learners (`AÖF` in Eskişehir, `AUZEF` in Istanbul, `sirtqi` and `kechki` tracks in Tashkent) who rarely rent student housing full-time. Removing open/extramural enrollments is essential, yet university-level breakdowns are published with a 6–12 month lag.
2. **Provincial GSB/KYK reporting gaps:** Türkiye's GSB publishes exact national bed counts every year (~996k–1.00M), whereas provincial totals for Istanbul and Ankara appear mainly in periodic parliamentary answers, municipal briefings, and local press compilations. Ranges are reported explicitly rather than masked as single exact censuses.
3. **Asking rents vs. contracted rents:** Endeksa and BETAM track listing prices per m², which can sit 5–10% above negotiated leases, while furnished student 1+1 flats near central campuses (Beşiktaş, Kadıköy, Bornova, Çankaya, Mirabad) command premiums and additional building fees (`aidat`).
4. **Wage benchmark asymmetry:** Türkiye's statutory net minimum wage (\$549) closely reflects actual entry-level formal earnings, whereas Uzbekistan's statutory minimum wage (\$112) functions mainly as a tax/benefit floor. Using a documented \$400 entry-level Tashkent graduate benchmark avoids artificially exaggerating Tashkent's ratio (357% under statutory MROT), while still showing both wages transparently.
5. **Conservative policy simulator:** The Tashkent KYK/PBSA simulator models direct compositional shifts in average student housing cost holding market unit rents fixed. It does not assume an unestimated rent-supply elasticity, so real-world private rent relief could be slightly larger if new beds ease pressure near campus metro lines.
