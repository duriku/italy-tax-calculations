#!/usr/bin/env python3
"""
Italy Impatriate Regime (2025) — Net Pay Calculator

What it does
------------
- Applies employee INPS with 2025 ceiling.
- Computes IRPEF 2025 via progressive brackets.
- Handles Impatriate relief:
  * with child: 60% exemption => 40% taxable base
  * normal: no exemption => 100% taxable base
- Produces detailed step-by-step breakdown, plus side-by-side comparison.
- Saves CSV and XLSX outputs.

Assumptions
-----------
- Employee (private-sector) standard INPS employee rates:
  - 9.19% up to €55,448
  - +1% (i.e., 10.19%) between €55,449 and the INPS cap
  - 0% above the cap (INPS_CAP below)
- IRPEF 2025 brackets (national only, no addizionali):
  - 23% to €28,000
  - 35% from €28,001 to €50,000
  - 43% above €50,000
- Order: Gross -> minus employee INPS -> (Impatriate reduction) -> IRPEF
- Excludes addizionali regionali/comunali and any detrazioni/credits, fringe benefits, etc.

Requires
--------
pip install pandas openpyxl
"""

from __future__ import annotations
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict

# ====== Parameters (2025) ======
GROSS_LIST = [150_000, 160_000, 170_000, 180_000, 190_000, 200_000, 250_000]

LOWER_BAND = 55_448.00           # INPS threshold where extra 1% starts
INPS_BASE_RATE = 0.0919          # 9.19% up to LOWER_BAND
INPS_EXTRA_RATE = 0.01           # +1% above LOWER_BAND (=> 10.19% marginal)
INPS_CAP = 119_650.00            # Employee contributions capped at this income

# IRPEF brackets (national schedule)
IRPEF_BRACKETS = [
    (28_000.00, 0.23),
    (50_000.00, 0.35),
    (float("inf"), 0.43),
]

# Impatriate reduction factors
TAXABLE_FACTOR_WITH_CHILD = 0.40  # 60% exemption
TAXABLE_FACTOR_NORMAL = 1.00      # no exemption


# ====== Core calculators ======
def employee_inps_capped(gross: float) -> float:
    """
    Employee INPS with cap:
      - 9.19% up to 55,448
      - 10.19% from 55,449 up to INPS_CAP
      - 0 above INPS_CAP
    """
    if gross <= LOWER_BAND:
        return gross * INPS_BASE_RATE
    elif gross <= INPS_CAP:
        base = LOWER_BAND * INPS_BASE_RATE
        extra = (gross - LOWER_BAND) * (INPS_BASE_RATE + INPS_EXTRA_RATE)
        return base + extra
    else:
        base = LOWER_BAND * INPS_BASE_RATE
        extra = (INPS_CAP - LOWER_BAND) * (INPS_BASE_RATE + INPS_EXTRA_RATE)
        return base + extra


def irpef_tax(taxable_income: float) -> float:
    """
    IRPEF progressive tax for 2025 (national only).
    Brackets:
      - 23% up to 28k
      - 35% 28,001–50k
      - 43% > 50k
    """
    if taxable_income <= 0:
        return 0.0

    tax = 0.0
    remaining = taxable_income

    # 23% up to 28k
    first_cap = 28_000.00
    amt = min(remaining, first_cap)
    tax += amt * 0.23
    remaining -= amt
    if remaining <= 0:
        return tax

    # 35% from 28,001 to 50,000
    second_cap = 50_000.00 - first_cap
    amt = min(remaining, second_cap)
    tax += amt * 0.35
    remaining -= amt
    if remaining <= 0:
        return tax

    # 43% above 50,000
    tax += remaining * 0.43
    return tax


# ====== Data models ======
@dataclass
class ResultRow:
    gross_annual: float
    gross_monthly: float
    inps_employee: float
    taxable_after_inps: float
    irpef_base_child: float
    irpef_due_child: float
    net_annual_child: float
    net_monthly_child: float
    eff_burden_child: float
    irpef_base_normal: float
    irpef_due_normal: float
    net_annual_normal: float
    net_monthly_normal: float
    eff_burden_normal: float
    annual_saving_vs_normal: float
    monthly_saving_vs_normal: float
    pct_saving_vs_normal: float


def compute_row(gross: float) -> ResultRow:
    inps = employee_inps_capped(gross)
    taxable_after_inps = gross - inps

    # With child (Impatriate)
    base_child = taxable_after_inps * TAXABLE_FACTOR_WITH_CHILD
    irpef_child = irpef_tax(base_child)
    net_child = gross - inps - irpef_child

    # Normal (no relief)
    base_norm = taxable_after_inps * TAXABLE_FACTOR_NORMAL
    irpef_norm = irpef_tax(base_norm)
    net_norm = gross - inps - irpef_norm

    annual_saving = net_child - net_norm
    pct_saving = (annual_saving / net_norm) if net_norm > 0 else 0.0

    return ResultRow(
        gross_annual=gross,
        gross_monthly=round(gross / 12, 2),
        inps_employee=round(inps, 2),
        taxable_after_inps=round(taxable_after_inps, 2),
        irpef_base_child=round(base_child, 2),
        irpef_due_child=round(irpef_child, 2),
        net_annual_child=round(net_child, 2),
        net_monthly_child=round(net_child / 12, 2),
        eff_burden_child=round((inps + irpef_child) / gross, 4),
        irpef_base_normal=round(base_norm, 2),
        irpef_due_normal=round(irpef_norm, 2),
        net_annual_normal=round(net_norm, 2),
        net_monthly_normal=round(net_norm / 12, 2),
        eff_burden_normal=round((inps + irpef_norm) / gross, 4),
        annual_saving_vs_normal=round(annual_saving, 2),
        monthly_saving_vs_normal=round(annual_saving / 12, 2),
        pct_saving_vs_normal=round(pct_saving, 4),
    )


def build_dataframe(gross_list: List[float]) -> pd.DataFrame:
    rows = [compute_row(g) for g in gross_list]
    data: List[Dict] = [r.__dict__ for r in rows]
    df = pd.DataFrame(data)
    # Nice column order
    cols = [
        "gross_annual", "gross_monthly",
        "inps_employee", "taxable_after_inps",
        "irpef_base_child", "irpef_due_child", "net_annual_child", "net_monthly_child", "eff_burden_child",
        "irpef_base_normal", "irpef_due_normal", "net_annual_normal", "net_monthly_normal", "eff_burden_normal",
        "annual_saving_vs_normal", "monthly_saving_vs_normal", "pct_saving_vs_normal",
    ]
    df = df[cols]
    # Prettify column headers
    df.columns = [
        "Gross annual (€)", "Gross monthly (€)",
        "Employee INPS (€)", "Taxable after INPS (€)",
        "IRPEF base (40%) (€)", "IRPEF due (with child) (€)", "Net annual (with child) (€)", "Net monthly (with child) (€)", "Eff. burden (with child)",
        "IRPEF base normal (€)", "IRPEF due normal (€)", "Net annual normal (€)", "Net monthly normal (€)", "Eff. burden normal",
        "Annual saving vs normal (€)", "Monthly saving vs normal (€)", "Saving vs normal (%)",
    ]
    return df


def main():
    df = build_dataframe(GROSS_LIST)

    # Save to CSV/XLSX
    df.to_csv("italy_impatriate_2025_with_child_vs_normal_detailed.csv", index=False)
    try:
        df.to_excel("italy_impatriate_2025_with_child_vs_normal_detailed.xlsx", index=False)
    except Exception as e:
        print("Note: Could not write XLSX (install openpyxl). Error:", e)

    # Show a quick preview
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
