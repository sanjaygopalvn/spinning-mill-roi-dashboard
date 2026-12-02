import math
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spinning Mill ROI Dashboard",
    page_icon="🧵",
    layout="wide",
)

# Prevent metric value truncation across desktop, tablet, and mobile screens
st.markdown(
    """
    <style>
    [data-testid="stMetricValue"] {
        font-size: clamp(1.1rem, 1.8vw, 1.65rem) !important;
        white-space: normal !important;
        overflow-wrap: break-word !important;
        line-height: 1.25 !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.85rem !important;
        white-space: normal !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DB_PATH = Path("spinning_mill_scenarios.db")


@dataclass
class MillParameters:
    num_machines: int = 21
    spindles_per_machine: int = 1632
    yarn_count_ne: float = 30.0
    twist_multiplier_tm: float = 3.85
    efficiency_pct: float = 95.0
    utilization_pct: float = 97.0
    shifts_per_day: int = 3
    working_days_per_year: int = 360
    yarn_selling_price: float = 161.0
    marginal_profit_per_kg: float = 20.0

    # Module 1: Higher Productivity
    rpm_before: float = 17400.0
    rpm_after: float = 17500.0
    conv_cost_before: float = 130.0
    addl_conv_cost_after: float = 0.30

    # Module 2: Hard Waste
    hard_waste_price: float = 70.0
    hard_waste_before_pct: float = 0.55
    hard_waste_after_pct: float = 0.30
    hard_waste_margin_per_kg: float = 6.0

    # Module 3: Clearer Cuts (Air)
    clearer_cuts_before: float = 105.0
    clearer_cuts_after: float = 55.0
    air_litres_per_splice: float = 4.5
    air_cost_per_cf: float = 0.03

    # Module 4: Pneumafil Waste
    pneumafil_waste_price: float = 85.0
    pneumafil_before_pct: float = 2.5
    pneumafil_after_pct: float = 1.0

    # Module 5: Comber Noil Optimization
    comber_noil_price: float = 115.0
    comber_noil_before_pct: float = 17.0
    comber_noil_after_pct: float = 16.5

    @property
    def total_spindles(self) -> int:
        return self.num_machines * self.spindles_per_machine

    @property
    def tpi(self) -> float:
        return self.twist_multiplier_tm * math.sqrt(self.yarn_count_ne)

    def gpss_100(self, rpm: float) -> float:
        return (rpm * 60.0 * 8.0 * 453.6) / (
            self.tpi * 36.0 * 840.0 * self.yarn_count_ne
        )

    def actual_gpss(self, rpm: float) -> float:
        return (
            self.gpss_100(rpm)
            * (self.efficiency_pct / 100.0)
            * (self.utilization_pct / 100.0)
        )


def format_inr_compact(amount: float) -> str:
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1e7:
        return f"{sign}₹{abs_val / 1e7:.2f} Cr"
    if abs_val >= 1e5:
        return f"{sign}₹{abs_val / 1e5:.2f} L"
    return f"{sign}₹{abs_val:,.0f}"


def calculate_all_modules(p: MillParameters) -> dict:
    total_spindles = p.total_spindles
    total_shifts = p.shifts_per_day * p.working_days_per_year

    # 1. Higher Productivity
    gpss_b = p.actual_gpss(p.rpm_before)
    gpss_a = p.actual_gpss(p.rpm_after)
    prod_gain_ratio = (p.rpm_after - p.rpm_before) / p.rpm_before

    yr_prod_b = (gpss_b / 1000.0) * total_shifts * total_spindles
    yr_prod_a = (gpss_a / 1000.0) * total_shifts * total_spindles
    addl_yarn_prod = yr_prod_a - yr_prod_b

    conv_cost_a = p.conv_cost_before / (1.0 + prod_gain_ratio)
    net_conv_saving_per_kg = p.conv_cost_before - (conv_cost_a + p.addl_conv_cost_after)
    prod_direct_saving = net_conv_saving_per_kg * yr_prod_a
    prod_extra_profit = addl_yarn_prod * p.marginal_profit_per_kg

    # Base annual production per spindle (kg)
    prod_per_spindle_yr = (gpss_a / 1000.0) * total_shifts

    # 2. Hard Waste
    hw_gap = p.yarn_selling_price - p.hard_waste_price
    hw_kg_b = prod_per_spindle_yr * (p.hard_waste_before_pct / 100.0)
    hw_kg_a = prod_per_spindle_yr * (p.hard_waste_after_pct / 100.0)
    hw_direct_saving = ((hw_kg_b - hw_kg_a) * hw_gap) * total_spindles
    hw_extra_profit = ((hw_kg_b - hw_kg_a) * total_spindles) * p.hard_waste_margin_per_kg

    # 3. Clearer Cuts (Compressed Air)
    km_per_kg = (p.yarn_count_ne * 840.0 * 0.9144) / 1000.0
    km_per_spindle_yr = prod_per_spindle_yr * km_per_kg
    cuts_reduced = (km_per_spindle_yr / 100.0) * (
        p.clearer_cuts_before - p.clearer_cuts_after
    )
    air_cf_saved = (cuts_reduced * p.air_litres_per_splice) / 28.3168
    air_direct_saving = (air_cf_saved * p.air_cost_per_cf) * total_spindles

    # 4. Pneumafil Waste
    pneu_gap = p.yarn_selling_price - p.pneumafil_waste_price
    pneu_kg_b = prod_per_spindle_yr * (
        p.pneumafil_before_pct / (100.0 - p.pneumafil_before_pct)
    )
    pneu_kg_a = prod_per_spindle_yr * (
        p.pneumafil_after_pct / (100.0 - p.pneumafil_after_pct)
    )
    pneu_direct_saving = ((pneu_kg_b - pneu_kg_a) * pneu_gap) * total_spindles
    pneu_extra_profit = (
        (pneu_kg_b - pneu_kg_a) * total_spindles
    ) * p.marginal_profit_per_kg

    # 5. Comber Noil Optimization
    noil_gap = p.yarn_selling_price - p.comber_noil_price
    noil_kg_b = prod_per_spindle_yr * (
        p.comber_noil_before_pct / (100.0 - p.comber_noil_before_pct)
    )
    noil_kg_a = prod_per_spindle_yr * (
        p.comber_noil_after_pct / (100.0 - p.comber_noil_after_pct)
    )
    noil_direct_saving = ((noil_kg_b - noil_kg_a) * noil_gap) * total_spindles
    noil_extra_profit = (
        (noil_kg_b - noil_kg_a) * total_spindles
    ) * p.marginal_profit_per_kg

    modules = [
        {
            "Module": "1. Higher Productivity",
            "Direct Saving (INR)": prod_direct_saving,
            "Extra Yarn Profit (INR)": prod_extra_profit,
            "Total Benefit (INR)": prod_direct_saving + prod_extra_profit,
        },
        {
            "Module": "2. Hard Waste Reduction",
            "Direct Saving (INR)": hw_direct_saving,
            "Extra Yarn Profit (INR)": hw_extra_profit,
            "Total Benefit (INR)": hw_direct_saving + hw_extra_profit,
        },
        {
            "Module": "3. Clearer Cuts (Air)",
            "Direct Saving (INR)": air_direct_saving,
            "Extra Yarn Profit (INR)": 0.0,
            "Total Benefit (INR)": air_direct_saving,
        },
        {
            "Module": "4. Pneumafil Waste",
            "Direct Saving (INR)": pneu_direct_saving,
            "Extra Yarn Profit (INR)": pneu_extra_profit,
            "Total Benefit (INR)": pneu_direct_saving + pneu_extra_profit,
        },
        {
            "Module": "5. Comber Noil Opt.",
            "Direct Saving (INR)": noil_direct_saving,
            "Extra Yarn Profit (INR)": noil_extra_profit,
            "Total Benefit (INR)": noil_direct_saving + noil_extra_profit,
        },
    ]

    df = pd.DataFrame(modules)
    grand_total = df["Total Benefit (INR)"].sum()
    df["Share (%)"] = (df["Total Benefit (INR)"] / grand_total) * 100.0

    return {
        "df": df,
        "grand_total": grand_total,
        "per_spindle": grand_total / total_spindles,
        "gpss_before": gpss_b,
        "gpss_after": gpss_a,
        "tpi": p.tpi,
        "total_spindles": total_spindles,
    }


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS roi_scenarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                scenario_name TEXT,
                yarn_count_ne REAL,
                total_spindles INTEGER,
                rpm_before REAL,
                rpm_after REAL,
                gpss_after REAL,
                prod_total REAL,
                hw_total REAL,
                air_total REAL,
                pneu_total REAL,
                noil_total REAL,
                grand_total REAL,
                per_spindle REAL
            )
            """
        )


def save_scenario(name: str, p: MillParameters, res: dict):
    df = res["df"]
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO roi_scenarios (
                created_at, scenario_name, yarn_count_ne, total_spindles,
                rpm_before, rpm_after, gpss_after, prod_total, hw_total,
                air_total, pneu_total, noil_total, grand_total, per_spindle
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                name,
                p.yarn_count_ne,
                res["total_spindles"],
                p.rpm_before,
                p.rpm_after,
                round(res["gpss_after"], 2),
                round(df.loc[0, "Total Benefit (INR)"], 2),
                round(df.loc[1, "Total Benefit (INR)"], 2),
                round(df.loc[2, "Total Benefit (INR)"], 2),
                round(df.loc[3, "Total Benefit (INR)"], 2),
                round(df.loc[4, "Total Benefit (INR)"], 2),
                round(res["grand_total"], 2),
                round(res["per_spindle"], 2),
            ),
        )


def load_scenarios() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT * FROM roi_scenarios ORDER BY id DESC", conn
        )


def clear_scenarios():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM roi_scenarios")


def main():
    init_db()

    st.title("🧵 Spinning Mill Process Optimization & ROI Dashboard")
    st.caption(
        "5-Module Decision-Support Prototype | Productivity, Hard Waste, Clearer Cuts, Pneumafil & Comber Noil"
    )

    with st.sidebar:
        st.header("Mill & Process Inputs")
        scenario_name = st.text_input(
            "Scenario Label", value="30 Ne Compact - 5-Module Baseline"
        )
        capex_inr = st.number_input(
            "Optional Upgrade CapEx (INR)", min_value=0.0, value=0.0, step=50000.0
        )

        with st.expander("1. General Mill & Yarn Specs", expanded=True):
            num_machines = st.number_input("Ring Frames", min_value=1, value=21)
            spindles_per_mc = st.number_input(
                "Spindles / Frame", min_value=1, value=1632
            )
            yarn_count = st.number_input(
                "Yarn Count (Ne)", min_value=1.0, value=30.0, step=1.0
            )
            tm = st.number_input(
                "Twist Multiplier (TM)", min_value=1.0, value=3.85, step=0.05
            )
            eff = st.slider("Efficiency (%)", 50.0, 100.0, 95.0, 0.5)
            util = st.slider("Utilization (%)", 50.0, 100.0, 97.0, 0.5)
            yarn_price = st.number_input(
                "Yarn Selling Price (INR/kg)", min_value=1.0, value=161.0
            )
            margin_kg = st.number_input(
                "Marginal Profit (INR/kg)", min_value=0.0, value=20.0
            )

        with st.expander("2. Higher Productivity (RPM)"):
            rpm_b = st.number_input("Spindle Speed Before (RPM)", value=17400.0, step=100.0)
            rpm_a = st.number_input("Spindle Speed After (RPM)", value=17500.0, step=100.0)
            conv_b = st.number_input("Conversion Cost Before (INR/kg)", value=130.0)
            addl_conv = st.number_input("Extra Power/Wear Cost (INR/kg)", value=0.30)

        with st.expander("3. Hard Waste Reduction"):
            hw_price = st.number_input("Hard Waste Price (INR/kg)", value=70.0)
            hw_b = st.number_input("Hard Waste Before (%)", value=0.55, step=0.05)
            hw_a = st.number_input("Hard Waste After (%)", value=0.30, step=0.05)
            hw_margin = st.number_input("Hard Waste Extra Margin (INR/kg)", value=6.0)

        with st.expander("4. Clearer Cuts (Air)"):
            cuts_b = st.number_input("Clearer Cuts Before (/100 km)", value=105.0)
            cuts_a = st.number_input("Clearer Cuts After (/100 km)", value=55.0)
            air_litres = st.number_input("Air / Splice (Litres)", value=4.5)
            air_cost = st.number_input("Air Cost (INR / cf)", value=0.03)

        with st.expander("5. Pneumafil Waste Reduction"):
            pneu_price = st.number_input("Pneumafil Waste Price (INR/kg)", value=85.0)
            pneu_b = st.number_input("Pneumafil Waste Before (%)", value=2.5, step=0.1)
            pneu_a = st.number_input("Pneumafil Waste After (%)", value=1.0, step=0.1)

        with st.expander("6. Comber Noil Optimization"):
            noil_price = st.number_input("Comber Noil Price (INR/kg)", value=115.0)
            noil_b = st.number_input("Comber Noil Before (%)", value=17.0, step=0.1)
            noil_a = st.number_input("Comber Noil After (%)", value=16.5, step=0.1)

    params = MillParameters(
        num_machines=int(num_machines),
        spindles_per_machine=int(spindles_per_mc),
        yarn_count_ne=float(yarn_count),
        twist_multiplier_tm=float(tm),
        efficiency_pct=float(eff),
        utilization_pct=float(util),
        yarn_selling_price=float(yarn_price),
        marginal_profit_per_kg=float(margin_kg),
        rpm_before=float(rpm_b),
        rpm_after=float(rpm_a),
        conv_cost_before=float(conv_b),
        addl_conv_cost_after=float(addl_conv),
        hard_waste_price=float(hw_price),
        hard_waste_before_pct=float(hw_b),
        hard_waste_after_pct=float(hw_a),
        hard_waste_margin_per_kg=float(hw_margin),
        clearer_cuts_before=float(cuts_b),
        clearer_cuts_after=float(cuts_a),
        air_litres_per_splice=float(air_litres),
        air_cost_per_cf=float(air_cost),
        pneumafil_waste_price=float(pneu_price),
        pneumafil_before_pct=float(pneu_b),
        pneumafil_after_pct=float(pneu_a),
        comber_noil_price=float(noil_price),
        comber_noil_before_pct=float(noil_b),
        comber_noil_after_pct=float(noil_a),
    )

    res = calculate_all_modules(params)

    # Top KPI Row (responsive font + compact INR + full figure caption)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Annual Mill Benefit",
        format_inr_compact(res["grand_total"]),
        delta=f"₹{res['grand_total']:,.0f} exact",
        delta_color="off",
    )
    c2.metric(
        "Benefit / Spindle / Yr",
        f"₹{res['per_spindle']:,.2f}",
        delta=f"{res['total_spindles']:,} spindles",
        delta_color="off",
    )
    c3.metric(
        "Actual GPSS (g)",
        f"{res['gpss_before']:.1f} → {res['gpss_after']:.1f}",
        delta=f"+{res['gpss_after'] - res['gpss_before']:.2f} g/shift",
    )

    if capex_inr > 0 and res["grand_total"] > 0:
        payback_months = (capex_inr / res["grand_total"]) * 12.0
        c4.metric(
            "Simple Payback",
            f"{payback_months:.1f} Months",
            delta=f"TPI {res['tpi']:.2f}",
            delta_color="off",
        )
    else:
        c4.metric(
            "Spindles & Twist",
            f"{res['total_spindles']:,}",
            delta=f"TPI: {res['tpi']:.2f}",
            delta_color="off",
        )

    st.divider()

    # Breakdown Table & Chart
    left, right = st.columns([1.2, 1.0])

    with left:
        st.subheader("Module-Wise Financial Impact Breakdown")
        display_df = res["df"].copy()
        for col in [
            "Direct Saving (INR)",
            "Extra Yarn Profit (INR)",
            "Total Benefit (INR)",
        ]:
            display_df[col] = display_df[col].map(lambda x: f"₹{x:,.2f}")
        display_df["Share (%)"] = display_df["Share (%)"].map(lambda x: f"{x:.1f}%")
        st.dataframe(display_df, width="stretch", hide_index=True)

    with right:
        st.subheader("Benefit Share by Module (INR)")
        chart_df = res["df"].set_index("Module")[
            ["Direct Saving (INR)", "Extra Yarn Profit (INR)"]
        ]
        st.bar_chart(chart_df)

    st.divider()

    # SQLite Scenario Logging & Comparison
    st.subheader("Saved Scenarios (SQLite Comparison Log)")
    b1, b2, _ = st.columns([1, 1, 3])
    with b1:
        if st.button("Save Scenario to SQLite DB", type="primary"):
            save_scenario(scenario_name, params, res)
            st.success(f"Saved '{scenario_name}' to {DB_PATH.name}")
    with b2:
        if st.button("Clear Saved History"):
            clear_scenarios()
            st.warning("Cleared all saved scenarios.")

    saved_df = load_scenarios()
    if not saved_df.empty:
        st.dataframe(saved_df, width="stretch", hide_index=True)
        csv_bytes = saved_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Scenario Comparison (CSV)",
            data=csv_bytes,
            file_name="spinning_mill_roi_scenarios.csv",
            mime="text/csv",
        )
    else:
        st.info(
            "No scenarios logged yet. Adjust inputs in the sidebar and click 'Save Scenario to SQLite DB'."
        )


if __name__ == "__main__":
    main()
