import pandas as pd

# === Assumptions for 2025 ===
INPS_RATE = 0.2607
INPS_CEILING_BASE = 119_650.00  # income cap for INPS contributions
REGION_MUNI_RATE = 0.02         # avg regional + municipal surtax
BRACKETS = [
    (28_000, 0.23),
    (50_000, 0.35),
    (float("inf"), 0.43),
]

def irpef_progressive(taxable_income: float) -> float:
    """Calculate IRPEF based on 2025 brackets."""
    remaining = taxable_income
    tax = 0.0
    lower = 0.0
    for upper, rate in BRACKETS:
        band = min(remaining, upper - lower)
        if band > 0:
            tax += band * rate
            remaining -= band
            lower = upper
        if remaining <= 0:
            break
    return tax

def compute_scenario(gross: float, taxable_fraction: float):
    """Compute INPS, IRPEF, surtax, total, net, effective rate for given income."""
    # INPS contributions (always on full gross, capped)
    inps_base = min(gross, INPS_CEILING_BASE)
    inps = inps_base * INPS_RATE
    # Taxable base (depends on impatriate fraction)
    taxable = gross * taxable_fraction
    irpef = irpef_progressive(taxable)
    surtax = taxable * REGION_MUNI_RATE
    total_tax = irpef + surtax
    net = gross - inps - total_tax
    effective_rate = (inps + total_tax) / gross if gross else 0.0
    return inps, irpef, surtax, total_tax, net, effective_rate

def compare_incomes(incomes):
    """Return DataFrame comparing No Impatriate, Impatriate 50%, and Impatriate 40% (child)."""
    rows = []
    for g in incomes:
        inps, irpef_no, sur_no, tot_no, net_no, eff_no = compute_scenario(g, 1.0)
        _, irpef_i50, sur_i50, tot_i50, net_i50, eff_i50 = compute_scenario(g, 0.5)
        _, irpef_i40, sur_i40, tot_i40, net_i40, eff_i40 = compute_scenario(g, 0.4)
        rows.append({
            "Gross (€)": g,
            "INPS (€)": round(inps, 2),
            # No Impatriate
            "IRPEF_NoImp (€)": round(irpef_no, 2),
            "Surtax_NoImp (€)": round(sur_no, 2),
            "TotalTax_NoImp (€)": round(tot_no, 2),
            "Net_NoImp (€)": round(net_no, 2),
            "EffRate_NoImp (%)": round(eff_no * 100, 2),
            # Impatriate 50%
            "IRPEF_Imp50 (€)": round(irpef_i50, 2),
            "Surtax_Imp50 (€)": round(sur_i50, 2),
            "TotalTax_Imp50 (€)": round(tot_i50, 2),
            "Net_Imp50 (€)": round(net_i50, 2),
            "EffRate_Imp50 (%)": round(eff_i50 * 100, 2),
            # Impatriate 40% (with child)
            "IRPEF_Imp40Child (€)": round(irpef_i40, 2),
            "Surtax_Imp40Child (€)": round(sur_i40, 2),
            "TotalTax_Imp40Child (€)": round(tot_i40, 2),
            "Net_Imp40Child (€)": round(net_i40, 2),
            "EffRate_Imp40Child (%)": round(eff_i40 * 100, 2),
        })
    return pd.DataFrame(rows)



# ---- UK self-employed (England/Wales) 2025/26 ----
# Sources (summarised):
# - Income Tax bands: PA £12,570; 20% to £50,270; 40% to £125,140; 45% above. PA tapers £1 per £2 over £100k.
# - Class 4 NI: 6% between LPL £12,570 and UPL £50,270; 2% above UPL. Class 2 not due (can be voluntary).
# GOV.UK refs: income tax bands & NIC rates (2025/26).

UK_PA = 12_570.00
UK_BASIC_LIMIT = 50_270.00
UK_ADDL_THRESH = 125_140.00

# Personal Allowance taper: reduced by £1 for every £2 of income over £100k, to £0 at £125,140.
def tapered_personal_allowance(income: float) -> float:
    if income <= 100_000:
        return UK_PA
    reduction = (income - 100_000) / 2.0
    return max(0.0, UK_PA - reduction)

def uk_income_tax_2025_26(income: float) -> float:
    pa = tapered_personal_allowance(income)
    taxable = max(0.0, income - pa)
    tax = 0.0
    # 20% up to basic limit
    basic_band = max(0.0, min(taxable, UK_BASIC_LIMIT - pa))
    tax += basic_band * 0.20
    remaining = taxable - basic_band
    if remaining > 0:
        # 40% between basic limit and additional threshold
        higher_band_cap = UK_ADDL_THRESH - UK_BASIC_LIMIT
        higher_band = min(remaining, higher_band_cap)
        tax += higher_band * 0.40
        remaining -= higher_band
    if remaining > 0:
        # 45% above additional threshold
        tax += remaining * 0.45
    return tax

# Class 4 NI (self-employed): 6% between £12,570–£50,270; 2% above £50,270
def uk_class4_ni_2025_26(profit: float) -> float:
    LPL = 12_570.00
    UPL = 50_270.00
    if profit <= LPL:
        return 0.0
    main_band = min(max(0.0, profit - LPL), UPL - LPL) * 0.06
    upper_band = max(0.0, profit - UPL) * 0.02
    return main_band + upper_band

def uk_self_employed_table(incomes):
    import pandas as pd
    rows = []
    for g in incomes:
        # assume profit == gross for simple comparison (adjust if you have expenses)
        tax = uk_income_tax_2025_26(g)
        ni = uk_class4_ni_2025_26(g)
        total = tax + ni
        net = g - total
        eff = total / g * 100 if g else 0.0
        rows.append({
            "Gross (£)": g,
            "IncomeTax (£)": round(tax, 2),
            "Class4_NI (£)": round(ni, 2),
            "Total_Tax+NI (£)": round(total, 2),
            "Net (£)": round(net, 2),
            "EffRate (%)": round(eff, 2),
        })
    return pd.DataFrame(rows)



if __name__ == "__main__":
    incomes = [80_000, 90_000, 100_000, 110_000, 120_000, 130_000,140_000, 150_000, 160_000, 180_000, 200_000]
    df = compare_incomes(incomes)
    print(df.to_string(index=False))


    # Example usage alongside your Italy list:
    incomes = [80_000, 100_000, 120_000, 140_000, 160_000, 180_000, 200_000, 300_000]
    uk_df = uk_self_employed_table(incomes)
    print(uk_df.to_string(index=False))