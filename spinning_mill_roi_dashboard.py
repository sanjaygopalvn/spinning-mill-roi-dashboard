"""
Spinning Mill Process Optimization & ROI Web Dashboard (5 Modules + SQLite)
Run via: streamlit run spinning_mill_roi_dashboard.py
"""

from dataclasses import dataclass
from datetime import datetime
import math
import sqlite3
import pandas as pd
import streamlit as st

DB_FILE = "spinning_mill_scenarios.db"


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
    yarn_margin_per_kg: float = 20.0

    # Module 1: Higher Productivity
    rpm_before: float = 17400.0
    rpm_after: float = 17500.0
    conversion_cost_before: float = 130.0
    additional_conversion_cost: float = 0.30

    # Module 2: Hard Waste
    hard_waste_price: float = 70.0
    hard_waste_before_pct: float = 0.55
    hard_waste_after_pct: float = 0.30
    hard_waste_margin_per_kg: float = 6.0

    # Module 3: Clearer Cuts (Compressed Air)
    cuts_per_100km_before: float = 105.0
    cuts_per_100km_after: float = 55.0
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


def calculate_roi(p: MillParameters) -> dict:
    total_shifts = p.shifts_per_day * p.working_days_per_year
    gpss_before = p.actual_gpss(p.rpm_before)
    gpss_after = p.actual_gpss(p.rpm_after)

    prod_kg_spin_before = (gpss_before / 1000.0) * total_shifts
    prod_kg_spin_after = (gpss_after / 1000.0) * total_shifts

    mill_prod_before = prod_kg_spin_before * p.total_spindles
    mill_prod_after = prod_kg_spin_after * p.total_spindles

    # Module 1: Higher Productivity
    prod_gain_ratio = (p.rpm_after - p.rpm_before) / p.rpm_before
    conv_cost_after = p.conversion_cost_before / (1.0 + prod_gain_ratio)
    net_conv_saving_per_kg = p.conversion_cost_before - (
        conv_cost_after + p.additional_conversion_cost
    )
    m1_direct = net_conv_saving_per_kg * mill_prod_after
    m1_profit = (mill_prod_after - mill_prod_before) * p.yarn_margin_per_kg

    # Module 2: Hard Waste
    hw_gap = p.yarn_selling_price - p.hard_waste_price
    hw_saved_kg_spin = prod_kg_spin_after * (
        (p.hard_waste_before_pct - p.hard_waste_after_pct) / 100.0
    )
    m2_direct = hw_saved_kg_spin * hw_gap * p.total_spindles
    m2_profit = hw_saved_kg_spin * p.total_spindles * p.hard_waste_margin_per_kg

    # Module 3: Clearer Cuts (Compressed Air)
    km_per_kg = (p.yarn_count_ne * 840.0 * 0.9144) / 1000.0
    km_spin_yr = prod_kg_spin_after * km_per_kg
    reduced_cuts = (km_spin_yr / 100.0) * (
        p.cuts_per_100km_before - p.cuts_per_100km_after
    )
    reduced_cf = (reduced_cuts * p.air_litres_per_splice) / 28.3168
    m3_direct = reduced_cf * p.air_cost_per_cf * p.total_spindles
    m3_profit = 0.0

    # Module 4: Pneumafil Waste
    pn_gap = p.yarn_selling_price - p.pneumafil_waste_price
    pn_kg_before = prod_kg_spin_after * (
        p.pneumafil_before_pct / (100.0 - p.pneumafil_before_pct)
    )
    pn_kg_after = prod_kg_spin_after * (
        p.pneumafil_after_pct / (100.0 - p.pneumafil_after_pct)
    )
    pn_saved_kg_spin = pn_kg_before - pn_kg_after
    m4_direct = pn_saved_kg_spin * pn_gap * p.total_spindles
    m4_profit = pn_saved_kg_spin * p.total_spindles * p.yarn_margin_per_kg

    # Module 5: Comber Noil Optimization
    cn_gap = p.yarn_selling_price - p.comber_noil_price
    cn_kg_before = prod_kg_spin_after * (
        p.comber_noil_before_pct / (100.0 - p.comber_noil_before_pct)
    )
    cn_kg_after = prod_kg_spin_after * (
        p.comber_noil_after_pct / (100.0 - p.comber_noil_after_pct)
    )
    cn_saved_kg_spin = cn_kg_before - cn_kg_after
    m5_direct = cn_saved_kg_spin * cn_gap * p.total_spindles
    m5_profit = cn_saved_kg_spin * p.total_spindles * p.yarn_margin_per_kg

    rows = [
        {"Module": "1. Higher Productivity", "Direct Saving (INR)": m1_direct, "Extra Yarn Profit (INR)": m1_profit},
        {"Module": "2. Hard Waste Control", "Direct Saving (INR)": m2_direct, "Extra Yarn Profit (INR)": m2_profit},
        {"Module": "3. Clearer Cuts (Air)", "Direct Saving (INR)": m3_direct, "Extra Yarn Profit (INR)": m3_profit},
        {"Module": "4. Pneumafil Waste", "Direct Saving (INR)": m4_direct, "Extra Yarn Profit (INR)": m4_profit},
        {"Module": "5. Comber Noil Opt.", "Direct Saving (INR)": m5_direct, "Extra Yarn Profit (INR)": m5_profit},
    ]
    df = pd.DataFrame(rows)
    df["Total Benefit (INR)"] = df["Direct Saving (INR)"] + df["Extra Yarn Profit (INR)"]
    grand_total = float(df["Total Benefit (INR)"].sum())
    df["Share (%)"] = (df["Total Benefit (INR)"] / grand_total * 100.0) if grand_total else 0.0

    return {
        "df": df,
        "gpss_before": gpss_before,
        "gpss_after": gpss_after,
        "m1_total": m1_direct + m1_profit,
        "m2_total": m2_direct + m2_profit,
        "m3_total": m3_direct + m3_profit,
        "m4_total": m4_direct + m4_profit,
        "m5_total": m5_direct + m5_profit,
        "total_direct": float(df["Direct Saving (INR)"].sum()),
        "total_profit": float(df["Extra Yarn Profit (INR)"].sum()),
        "grand_total": grand_total,
        "per_spindle": grand_total / p.total_spindles,
    }


def init_db() -> None:
    with sqlite3.connect(DB_FILE) as conn:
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
                pneumafil_total REAL,
                comber_noil_total REAL,
                grand_total_inr REAL,
                benefit_per_spindle REAL
            )
            """
        )


def save_scenario(name: str, p: MillParameters, res: dict) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            """
            INSERT INTO roi_scenarios (
                created_at, scenario_name, yarn_count_ne, total_spindles,
                rpm_before, rpm_after, gpss_after, prod_total, hw_total,
                air_total, pneumafil_total, comber_noil_total,
                grand_total_inr, benefit_per_spindle
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                name,
                p.yarn_count_ne,
                p.total_spindles,
                p.rpm_before,
                p.rpm_after,
                round(res["gpss_after"], 2),
                round(res["m1_total"], 2),
                round(res["m2_total"], 2),
                round(res["m3_total"], 2),
                round(res["m4_total"], 2),
                round(res["m5_total"], 2),
                round(res["grand_total"], 2),
                round(res["per_spindle"], 2),
            ),
        )


def load_scenarios() -> pd.DataFrame:
    with sqlite3.connect(DB_FILE) as conn:
        return pd.read_sql_query(
            "SELECT * FROM roi_scenarios ORDER BY id DESC", conn
        )


def clear_scenarios() -> None:
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("DELETE FROM roi_scenarios")


def main() -> None:
    st.set_page_config(
        page_title="Spinning Mill ROI Calculator (5 Modules)",
        layout="wide",
    )
    init_db()

    st.title("Spinning Mill Process Optimization & ROI Dashboard")
    st.caption(
        "5-Module Decision-Support Prototype | Productivity, Hard Waste, Clearer Cuts, Pneumafil & Comber Noil"
    )

    p = MillParameters()
    with st.sidebar:
        st.header("Mill & Process Inputs")
        scenario_name = st.text_input(
            "Scenario Label", value="30 Ne Compact - 5-Module Baseline"
        )
        capex_inr = st.number_input(
            "Optional Upgrade CapEx (INR)", min_value=0.0, value=0.0, step=100000.0
        )

        with st.expander("1. General Mill & Yarn Specs", expanded=True):
            p.num_machines = st.number_input("Ring Frames", min_value=1, value=21)
            p.spindles_per_machine = st.number_input("Spindles / Frame", min_value=1, value=1632)
            p.yarn_count_ne = st.number_input("Yarn Count (Ne)", min_value=1.0, value=30.0, step=1.0)
            p.twist_multiplier_tm = st.number_input("Twist Multiplier (TM)", min_value=2.0, value=3.85, step=0.05)
            p.efficiency_pct = st.slider("Machine Efficiency (%)", 70.0, 100.0, 95.0, 0.5)
            p.utilization_pct = st.slider("Machine Utilization (%)", 70.0, 100.0, 97.0, 0.5)
            p.yarn_selling_price = st.number_input("Yarn Selling Price (INR/kg)", min_value=1.0, value=161.0)
            p.yarn_margin_per_kg = st.number_input("Yarn Contribution/Margin (INR/kg)", min_value=0.0, value=20.0)

        with st.expander("2. Higher Productivity (RPM)"):
            p.rpm_before = st.number_input("RPM Before", min_value=5000.0, value=17400.0, step=100.0)
            p.rpm_after = st.number_input("RPM After", min_value=5000.0, value=17500.0, step=100.0)
            p.conversion_cost_before = st.number_input("Conversion Cost Before (INR/kg)", min_value=1.0, value=130.0)
            p.additional_conversion_cost = st.number_input("Additional Power/Conv Cost (INR/kg)", min_value=0.0, value=0.30, step=0.05)

        with st.expander("3. Hard Waste Control"):
            p.hard_waste_price = st.number_input("Hard Waste Price (INR/kg)", min_value=0.0, value=70.0)
            p.hard_waste_before_pct = st.number_input("Hard Waste Before (%)", min_value=0.0, value=0.55, step=0.05)
            p.hard_waste_after_pct = st.number_input("Hard Waste After (%)", min_value=0.0, value=0.30, step=0.05)
            p.hard_waste_margin_per_kg = st.number_input("Hard Waste Extra Yarn Margin (INR/kg)", min_value=0.0, value=6.0)

        with st.expander("4. Clearer Cuts (Air)"):
            p.cuts_per_100km_before = st.number_input("Clearer Cuts Before (/100 km)", min_value=0.0, value=105.0)
            p.cuts_per_100km_after = st.number_input("Clearer Cuts After (/100 km)", min_value=0.0, value=55.0)
            p.air_litres_per_splice = st.number_input("Air per Splice (Litres)", min_value=0.1, value=4.5, step=0.1)
            p.air_cost_per_cf = st.number_input("Compressed Air Cost (INR/cf)", min_value=0.001, value=0.03, step=0.005, format="%.3f")

        with st.expander("5. Pneumafil Waste"):
            p.pneumafil_waste_price = st.number_input("Pneumafil Price (INR/kg)", min_value=0.0, value=85.0)
            p.pneumafil_before_pct = st.number_input("Pneumafil Before (%)", min_value=0.0, value=2.5, step=0.1)
            p.pneumafil_after_pct = st.number_input("Pneumafil After (%)", min_value=0.0, value=1.0, step=0.1)

        with st.expander("6. Comber Noil Optimization"):
            p.comber_noil_price = st.number_input("Average Comber Noil Price (INR/kg)", min_value=0.0, value=115.0)
            p.comber_noil_before_pct = st.number_input("Comber Noil Before (%)", min_value=0.0, value=17.0, step=0.1)
            p.comber_noil_after_pct = st.number_input("Comber Noil After (%)", min_value=0.0, value=16.5, step=0.1)

    res = calculate_roi(p)

    # Top KPI Metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Annual Mill Benefit", f"INR {res['grand_total']:,.0f}")
    c2.metric("Benefit per Spindle / Year", f"INR {res['per_spindle']:,.2f}")
    c3.metric(
        "Actual GPSS (Before -> After)",
        f"{res['gpss_before']:.2f} -> {res['gpss_after']:.2f} g",
    )
    if capex_inr > 0 and res["grand_total"] > 0:
        payback_months = (capex_inr / res["grand_total"]) * 12.0
        c4.metric("Simple Payback Period", f"{payback_months:.1f} Months")
    else:
        c4.metric("Total Spindles / TPI", f"{p.total_spindles:,} | {p.tpi:.2f}")

    st.divider()

    col_left, col_right = st.columns([1.3, 1.0])
    with col_left:
        st.subheader("Module-Wise Financial Impact Breakdown")
        display_df = res["df"].copy()
        for col in ["Direct Saving (INR)", "Extra Yarn Profit (INR)", "Total Benefit (INR)"]:
            display_df[col] = display_df[col].map(lambda x: f"{x:,.2f}")
        display_df["Share (%)"] = display_df["Share (%)"].map(lambda x: f"{x:.1f}%")
        st.dataframe(display_df, hide_index=True, width="stretch")

    with col_right:
        st.subheader("Benefit Share by Module (INR)")
        chart_df = res["df"].set_index("Module")[
            ["Direct Saving (INR)", "Extra Yarn Profit (INR)"]
        ]
        st.bar_chart(chart_df)

    st.divider()
    st.subheader("Saved Scenarios (SQLite Audit & Comparison Log)")
    b1, b2, b3 = st.columns([1.5, 1.5, 4])
    if b1.button("Save Scenario to SQLite DB", type="primary"):
        save_scenario(scenario_name, p, res)
        st.success(f"Saved '{scenario_name}' to {DB_FILE}")

    saved_df = load_scenarios()
    if not saved_df.empty:
        csv_bytes = saved_df.to_csv(index=False).encode("utf-8")
        b2.download_button(
            "Download Log as CSV",
            data=csv_bytes,
            file_name="spinning_mill_roi_scenarios.csv",
            mime="text/csv",
        )
        if b3.button("Clear History"):
            clear_scenarios()
            st.rerun()
        st.dataframe(saved_df, hide_index=True, width="stretch")
    else:
        st.info("No scenarios saved yet. Click 'Save Scenario to SQLite DB' to log this run.")


if __name__ == "__main__":
    main()
