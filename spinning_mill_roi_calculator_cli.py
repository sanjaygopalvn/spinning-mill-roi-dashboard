"""
Spinning Mill Process Optimization & ROI Calculator (Interactive CLI - 5 Modules)
Models financial impact across:
  1. Higher Productivity (Spindle Speed Increase)
  2. Hard Waste Reduction
  3. Clearer Cuts & Compressed Air Savings
  4. Pneumafil Waste Reduction (Roving Stop Motion)
  5. Comber Noil Optimization
"""

from dataclasses import dataclass
import math


@dataclass
class MillParameters:
    # General Mill & Yarn Parameters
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


def calculate_all_modules(p: MillParameters) -> dict:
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
    m1_extra_kg = mill_prod_after - mill_prod_before
    m1_profit = m1_extra_kg * p.yarn_margin_per_kg

    # Module 2: Hard Waste
    hw_gap = p.yarn_selling_price - p.hard_waste_price
    hw_kg_before = prod_kg_spin_after * (p.hard_waste_before_pct / 100.0)
    hw_kg_after = prod_kg_spin_after * (p.hard_waste_after_pct / 100.0)
    hw_saved_kg_spin = hw_kg_before - hw_kg_after
    m2_direct = hw_saved_kg_spin * hw_gap * p.total_spindles
    m2_extra_kg = hw_saved_kg_spin * p.total_spindles
    m2_profit = m2_extra_kg * p.hard_waste_margin_per_kg

    # Module 3: Clearer Cuts (Compressed Air)
    km_per_kg = (p.yarn_count_ne * 840.0 * 0.9144) / 1000.0
    km_spin_yr = prod_kg_spin_after * km_per_kg
    cuts_before = (km_spin_yr / 100.0) * p.cuts_per_100km_before
    cuts_after = (km_spin_yr / 100.0) * p.cuts_per_100km_after
    reduced_cuts = cuts_before - cuts_after
    reduced_litres = reduced_cuts * p.air_litres_per_splice
    reduced_cf = reduced_litres / 28.3168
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
    m4_extra_kg = pn_saved_kg_spin * p.total_spindles
    m4_profit = m4_extra_kg * p.yarn_margin_per_kg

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
    m5_extra_kg = cn_saved_kg_spin * p.total_spindles
    m5_profit = m5_extra_kg * p.yarn_margin_per_kg

    modules = [
        ("1. Higher Productivity", m1_direct, m1_profit),
        ("2. Hard Waste Control", m2_direct, m2_profit),
        ("3. Clearer Cuts (Air)", m3_direct, m3_profit),
        ("4. Pneumafil Waste", m4_direct, m4_profit),
        ("5. Comber Noil Opt.", m5_direct, m5_profit),
    ]

    total_direct = sum(m[1] for m in modules)
    total_profit = sum(m[2] for m in modules)
    grand_total = total_direct + total_profit

    return {
        "gpss_before": gpss_before,
        "gpss_after": gpss_after,
        "prod_kg_spin_after": prod_kg_spin_after,
        "modules": modules,
        "total_direct": total_direct,
        "total_profit": total_profit,
        "grand_total": grand_total,
        "per_spindle": grand_total / p.total_spindles,
    }


def prompt_float(label: str, default: float) -> float:
    while True:
        raw = input(f"  {label} [{default}]: ").strip()
        if raw == "":
            return default
        try:
            return float(raw)
        except ValueError:
            print("    -> Invalid input. Please enter a numeric value.")


def prompt_int(label: str, default: int) -> int:
    while True:
        raw = input(f"  {label} [{default}]: ").strip()
        if raw == "":
            return default
        try:
            return int(raw)
        except ValueError:
            print("    -> Invalid input. Please enter a whole number.")


def collect_parameters() -> MillParameters:
    p = MillParameters()
    choice = input(
        "Run with default 34,272-spindle 30 Ne mill values? (Y/n) [Y]: "
    ).strip().lower()
    if choice in ("", "y", "yes"):
        return p

    print("\n--- General Mill & Yarn Parameters ---")
    p.num_machines = prompt_int("Number of Ring Frames", p.num_machines)
    p.spindles_per_machine = prompt_int("Spindles per Machine", p.spindles_per_machine)
    p.yarn_count_ne = prompt_float("Yarn Count (Ne)", p.yarn_count_ne)
    p.twist_multiplier_tm = prompt_float("Twist Multiplier (TM)", p.twist_multiplier_tm)
    p.efficiency_pct = prompt_float("Machine Efficiency (%)", p.efficiency_pct)
    p.utilization_pct = prompt_float("Machine Utilization (%)", p.utilization_pct)
    p.yarn_selling_price = prompt_float("Yarn Selling Price (INR/kg)", p.yarn_selling_price)
    p.yarn_margin_per_kg = prompt_float("Standard Yarn Margin (INR/kg)", p.yarn_margin_per_kg)

    print("\n--- Module 1: Higher Productivity ---")
    p.rpm_before = prompt_float("Spindle Speed Before (RPM)", p.rpm_before)
    p.rpm_after = prompt_float("Spindle Speed After (RPM)", p.rpm_after)
    p.conversion_cost_before = prompt_float("Conversion Cost Before (INR/kg)", p.conversion_cost_before)
    p.additional_conversion_cost = prompt_float("Additional Power/Conv Cost (INR/kg)", p.additional_conversion_cost)

    print("\n--- Module 2: Hard Waste ---")
    p.hard_waste_price = prompt_float("Hard Waste Sale Price (INR/kg)", p.hard_waste_price)
    p.hard_waste_before_pct = prompt_float("Hard Waste Before (%)", p.hard_waste_before_pct)
    p.hard_waste_after_pct = prompt_float("Hard Waste After (%)", p.hard_waste_after_pct)
    p.hard_waste_margin_per_kg = prompt_float("Hard Waste Extra Yarn Margin (INR/kg)", p.hard_waste_margin_per_kg)

    print("\n--- Module 3: Clearer Cuts (Air) ---")
    p.cuts_per_100km_before = prompt_float("Clearer Cuts Before (/100 km)", p.cuts_per_100km_before)
    p.cuts_per_100km_after = prompt_float("Clearer Cuts After (/100 km)", p.cuts_per_100km_after)
    p.air_litres_per_splice = prompt_float("Air per Splice (Litres)", p.air_litres_per_splice)
    p.air_cost_per_cf = prompt_float("Compressed Air Cost (INR/cf)", p.air_cost_per_cf)

    print("\n--- Module 4: Pneumafil Waste ---")
    p.pneumafil_waste_price = prompt_float("Pneumafil Waste Price (INR/kg)", p.pneumafil_waste_price)
    p.pneumafil_before_pct = prompt_float("Pneumafil Waste Before (%)", p.pneumafil_before_pct)
    p.pneumafil_after_pct = prompt_float("Pneumafil Waste After (%)", p.pneumafil_after_pct)

    print("\n--- Module 5: Comber Noil Optimization ---")
    p.comber_noil_price = prompt_float("Average Comber Noil Price (INR/kg)", p.comber_noil_price)
    p.comber_noil_before_pct = prompt_float("Comber Noil Before (%)", p.comber_noil_before_pct)
    p.comber_noil_after_pct = prompt_float("Comber Noil After (%)", p.comber_noil_after_pct)

    return p


def print_report(p: MillParameters, res: dict) -> None:
    line = "=" * 78
    sub = "-" * 78
    print(f"\n{line}")
    print("SPINNING MILL PROCESS OPTIMIZATION & ROI SUMMARY (5 MODULES)".center(78))
    print(line)
    print(
        f"Mill Capacity : {p.total_spindles:,} Spindles ({p.num_machines} x {p.spindles_per_machine})   |   "
        f"Count: {p.yarn_count_ne:g} Ne (TPI: {p.tpi:.2f})"
    )
    print(
        f"Speed & GPSS  : {p.rpm_before:,.0f} -> {p.rpm_after:,.0f} RPM   |   "
        f"Actual GPSS: {res['gpss_before']:.2f} -> {res['gpss_after']:.2f} g"
    )
    print(sub)
    print(
        f"{'Optimization Module':<26} {'Direct Saving':>16} {'Extra Yarn Profit':>18} {'Total Benefit':>16}"
    )
    print(sub)
    for name, direct, profit in res["modules"]:
        tot = direct + profit
        print(f"{name:<26} {direct:>16,.2f} {profit:>18,.2f} {tot:>16,.2f}")
    print(sub)
    print(
        f"{'GRAND TOTAL (INR / YEAR)':<26} {res['total_direct']:>16,.2f} "
        f"{res['total_profit']:>18,.2f} {res['grand_total']:>16,.2f}"
    )
    print(f"{'ANNUAL BENEFIT / SPINDLE':<26} {'':>16} {'':>18} {res['per_spindle']:>16,.2f}")
    print(line)


def main() -> None:
    while True:
        params = collect_parameters()
        results = calculate_all_modules(params)
        print_report(params, results)
        again = input("\nRun another scenario? (y/N) [N]: ").strip().lower()
        if again not in ("y", "yes"):
            break


if __name__ == "__main__":
    main()
