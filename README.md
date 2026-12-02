# Spinning Mill Process Optimization & ROI Decision-Support Suite

🚀 [Launch Live Streamlit Dashboard] (https://spinning-mill-roi.streamlit.app)


An end-to-end financial impact and decision-support toolkit designed for spinning mill operations, process audits, and ERP costing validation. Built on 27 years of practical yarn-spinning technology experience, this project translates key shop-floor process parameters into actionable rupee savings across five core optimization levers.

---

## Core Optimization Modules (5-Lever Engine)

Using a baseline **34,272-spindle** compact spinning mill running **30 Ne** yarn (`17,400 -> 17,500 RPM`, `95%` efficiency, `97%` utilization, `3 shifts/day`, `360 days/year`), the model evaluates five high-impact operational levers:

| # | Optimization Module | Baseline -> Target | Financial Mechanism |
| :--- | :--- | :--- | :--- |
| **1** | **Higher Productivity** | `17,400 -> 17,500 RPM` (`+0.57%` GPSS) | Fixed conversion-cost dilution (`INR/kg`) net of incremental high-speed power (`INR 0.30/kg`), plus contribution margin on additional yarn output. |
| **2** | **Hard Waste Reduction** | `0.55% -> 0.30%` hard waste | Eliminates fiber value downgrade (`Yarn Price - Hard Waste Price`) and converts recovered fiber into saleable yarn. |
| **3** | **Clearer Cuts (Air)** | `105 -> 55 cuts / 100 km` | Converts reduced winding splices (`4.5 L/splice`) into saved compressed air (`litres` and `ft^3`) and compressor power savings (`INR 0.03/ft^3`). |
| **4** | **Pneumafil Waste** | `2.5% -> 1.0%` pneumafil | Uses net-to-gross roving feed math (`waste% / (100 - waste%)`) to quantify fiber downgrade savings and extra spun yarn profit. |
| **5** | **Comber Noil Optimization** | `17.0% -> 16.5%` noil extraction | Captures net fiber savings (`Yarn Price - Comber Noil Resale Price`) and incremental yarn margin from controlled noil reduction without compromising yarn quality. |

---

## Key Textile Engineering & Costing Formulas

* **Twist Per Inch (`TPI`):**
  `TPI = Twist_Multiplier * sqrt(Ne)`
* **Theoretical Production (`GPSS @ 100%`):**
  `GPSS_100 = (RPM * 60 * 8 * 453.6) / (TPI * 36 * 840 * Ne)`
* **Actual Shop-Floor Production (`Actual GPSS`):**
  `Actual_GPSS = GPSS_100 * (Efficiency% / 100) * (Utilization% / 100)`
* **Net-to-Gross Waste Conversion (Pneumafil & Comber Noil):**
  `Waste_kg_per_kg_Yarn = Waste% / (100 - Waste%)`
* **Compressed Air Volume Conversion:**
  `Cubic_Feet (ft^3) = Litres / 28.328`
* **Simple CapEx Payback Period:**
  `Payback_Months = (Investment_CapEx / Total_Annual_Benefit) * 12`

---

## Project Bundle Structure

```text
ROI Project/
├── README.md                                  # Project guide, formulas & setup instructions
├── spinning_mill_roi_dashboard.py             # Interactive Streamlit web dashboard + SQLite logger
├── spinning_mill_roi_calculator_cli.py        # Interactive command-line (CLI) simulator
├── Spinning_Mill_ROI_Master_Calculator.xlsx   # Linked 6-tab Excel workbook (5 modules + Summary)
└── spinning_mill_scenarios.db                 # SQLite database storing saved simulation runs
```

---

## Quick Start & Setup

### 1. Run the Interactive Streamlit Web Dashboard (Recommended)
Requires `streamlit` and `pandas` (included in Anaconda or installable via `pip`):

```bash
pip install streamlit pandas
streamlit run spinning_mill_roi_dashboard.py
```

* Adjust mill capacity, yarn count, RPM, waste percentages, and CapEx sliders in the left sidebar.
* View real-time KPI cards, module-wise stacked bar charts, and simple payback estimates.
* Save scenarios directly into `spinning_mill_scenarios.db` (`roi_scenarios_v2` table) and export comparison logs to CSV.

### 2. Run the Command-Line (CLI) Simulator
Uses only Python's standard library (`math`, `dataclasses`)—zero external packages required:

```bash
python spinning_mill_roi_calculator_cli.py
```

* Press `Enter` at prompts to run with default baseline mill values, or enter custom parameters live to compare multiple scenarios.

### 3. Master Excel Workbook
Open `Spinning_Mill_ROI_Master_Calculator.xlsx` in Microsoft Excel or LibreOffice Calc:
* Edit blue input cells on the **Executive Summary** tab to dynamically recalculate all five module tabs (`Higher Productivity`, `Hard Waste`, `Clearer Cuts`, `Pneumafil Waste`, and `Comber Noil`).

---

## Author & Domain Background
**Sanjay Gopal VN**  
Senior Textile Technologist & Spinning Process Optimization Specialist (27 Years Experience: Rieter India, Voltas/LMW, and Spinning Mill Operations)
