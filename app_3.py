#!/usr/bin/env python3
"""
Simple Italy Tax Calculator - With Child Scenario (Tuscany)
Focus: Monthly net pay comparison for Impatriate vs Normal taxation
Including Tuscany regional and municipal taxes
"""

# 2025 Parameters
INPS_LOWER_BAND = 55_448
INPS_BASE_RATE = 0.0919      # 9.19%
INPS_EXTRA_RATE = 0.01       # +1% = 10.19% total
INPS_CAP = 120_607

# Impatriate factors
CHILD_FACTOR = 0.40          # 60% exemption, 40% taxable
NORMAL_FACTOR = 1.00         # 100% taxable

# Tuscany regional + municipal taxes (2025)
TUSCANY_REGIONAL_RATES = [
    (15_000, 0.0142),        # 1.42% up to €15k
    (28_000, 0.0143),        # 1.43% from €15k to €28k
    (50_000, 0.0332),        # 3.32% from €28k to €50k
    (float("inf"), 0.0333),  # 3.33% above €50k
]
MUNICIPAL_RATE = 0.008       # Average 0.8% for Tuscany municipalities

def calculate_inps(gross_annual):
    """Calculate annual INPS employee contributions"""
    if gross_annual <= INPS_LOWER_BAND:
        return gross_annual * INPS_BASE_RATE
    elif gross_annual <= INPS_CAP:
        base = INPS_LOWER_BAND * INPS_BASE_RATE
        extra = (gross_annual - INPS_LOWER_BAND) * (INPS_BASE_RATE + INPS_EXTRA_RATE)
        return base + extra
    else:
        base = INPS_LOWER_BAND * INPS_BASE_RATE
        extra = (INPS_CAP - INPS_LOWER_BAND) * (INPS_BASE_RATE + INPS_EXTRA_RATE)
        return base + extra

def calculate_irpef(taxable_income):
    """Calculate IRPEF tax"""
    if taxable_income <= 0:
        return 0
    
    tax = 0
    # 23% up to 28k
    if taxable_income > 0:
        bracket1 = min(taxable_income, 28_000)
        tax += bracket1 * 0.23
        remaining = taxable_income - bracket1
        
        # 35% from 28k to 50k
        if remaining > 0:
            bracket2 = min(remaining, 22_000)  # 50k - 28k = 22k
            tax += bracket2 * 0.35
            remaining -= bracket2
            
            # 43% above 50k
            if remaining > 0:
                tax += remaining * 0.43
    
    return tax

def calculate_tuscany_regional_tax(taxable_income):
    """Calculate Tuscany regional tax with progressive rates"""
    if taxable_income <= 0:
        return 0
    
    tax = 0
    remaining = taxable_income
    lower_bound = 0
    
    for upper_bound, rate in TUSCANY_REGIONAL_RATES:
        if upper_bound == float("inf"):
            # Final bracket
            tax += remaining * rate
            break
        else:
            bracket_amount = min(remaining, upper_bound - lower_bound)
            if bracket_amount > 0:
                tax += bracket_amount * rate
                remaining -= bracket_amount
                lower_bound = upper_bound
            if remaining <= 0:
                break
    
    return tax

def calculate_municipal_tax(taxable_income):
    """Calculate municipal tax (flat rate)"""
    return taxable_income * MUNICIPAL_RATE

def calculate_scenario(gross_annual, is_impatriate=True):
    """Calculate net pay for given scenario"""
    # Step 1: INPS
    inps = calculate_inps(gross_annual)
    
    # Step 2: Taxable base after INPS
    after_inps = gross_annual - inps
    
    # Step 3: Apply impatriate reduction
    if is_impatriate:
        taxable_base = after_inps * CHILD_FACTOR
        scenario = "Impatriate (with child)"
    else:
        taxable_base = after_inps * NORMAL_FACTOR
        scenario = "Normal taxation"
    
    # Step 4: Calculate IRPEF
    irpef = calculate_irpef(taxable_base)
    
    # Step 5: Calculate Tuscany regional + municipal taxes
    regional_tax = calculate_tuscany_regional_tax(taxable_base)
    municipal_tax = calculate_municipal_tax(taxable_base)
    total_local_tax = regional_tax + municipal_tax
    
    # Step 6: Net calculation
    total_tax = inps + irpef + total_local_tax
    net_annual = gross_annual - total_tax
    net_monthly = net_annual / 12
    
    return {
        'scenario': scenario,
        'gross_annual': gross_annual,
        'gross_monthly': gross_annual / 12,
        'inps_annual': inps,
        'inps_monthly': inps / 12,
        'taxable_base': taxable_base,
        'irpef_annual': irpef,
        'irpef_monthly': irpef / 12,
        'regional_annual': regional_tax,
        'regional_monthly': regional_tax / 12,
        'municipal_annual': municipal_tax,
        'municipal_monthly': municipal_tax / 12,
        'total_local_annual': total_local_tax,
        'total_local_monthly': total_local_tax / 12,
        'net_annual': net_annual,
        'net_monthly': net_monthly,
        'effective_rate': total_tax / gross_annual * 100
    }

def compare_scenarios(gross_annual):
    """Compare impatriate vs normal for given gross salary with detailed breakdown"""
    
    print(f"\n{'='*80}")
    print(f"DETAILED BREAKDOWN FOR €{gross_annual:,.0f} ANNUAL GROSS")
    print(f"{'='*80}")
    
    # Calculate both scenarios
    impatriate = calculate_scenario(gross_annual, True)
    normal = calculate_scenario(gross_annual, False)
    
    # Side-by-side comparison table
    print(f"{'Item':<20} {'Impatriate (Child)':<20} {'Normal':<20}")
    print("-" * 80)
    print(f"{'Gross Annual:':<20} €{impatriate['gross_annual']:>17,.2f} €{normal['gross_annual']:>17,.2f}")
    print(f"{'INPS:':<20} €{impatriate['inps_annual']:>17,.2f} €{normal['inps_annual']:>17,.2f}")
    print(f"{'Taxable Base:':<20} €{impatriate['taxable_base']:>17,.2f} €{normal['taxable_base']:>17,.2f}")
    print(f"{'IRPEF:':<20} €{impatriate['irpef_annual']:>17,.2f} €{normal['irpef_annual']:>17,.2f}")
    print(f"{'Regional Tax:':<20} €{impatriate['regional_annual']:>17,.2f} €{normal['regional_annual']:>17,.2f}")
    print(f"{'Municipal Tax:':<20} €{impatriate['municipal_annual']:>17,.2f} €{normal['municipal_annual']:>17,.2f}")
    
    imp_total_tax = impatriate['inps_annual'] + impatriate['irpef_annual'] + impatriate['total_local_annual']
    norm_total_tax = normal['inps_annual'] + normal['irpef_annual'] + normal['total_local_annual']
    print(f"{'Total Taxes:':<20} €{imp_total_tax:>17,.2f} €{norm_total_tax:>17,.2f}")
    print(f"{'NET ANNUAL:':<20} €{impatriate['net_annual']:>17,.2f} €{normal['net_annual']:>17,.2f}")
    print(f"{'NET MONTHLY:':<20} €{impatriate['net_monthly']:>17,.2f} €{normal['net_monthly']:>17,.2f}")
    
    imp_net_pct = (impatriate['net_annual']/impatriate['gross_annual']*100)
    norm_net_pct = (normal['net_annual']/normal['gross_annual']*100)
    print(f"{'Net %:':<20} {imp_net_pct:>18.1f}% {norm_net_pct:>18.1f}%")
    
    # Show savings
    monthly_saving = impatriate['net_monthly'] - normal['net_monthly']
    annual_saving = impatriate['net_annual'] - normal['net_annual']
    saving_pct = (monthly_saving / normal['net_monthly']) * 100
    
    print("\n" + "-" * 80)
    print(f"{'IMPATRIATE BENEFIT:':<20}")
    print(f"{'Annual Saving:':<20} €{annual_saving:>17,.2f}")
    print(f"{'Monthly Saving:':<20} €{monthly_saving:>17,.2f}")
    print(f"{'Benefit %:':<20} {saving_pct:>18.1f}%")
    
    return {
        'impatriate_monthly': impatriate['net_monthly'],
        'normal_monthly': normal['net_monthly'],
        'impatriate_annual': impatriate['net_annual'],
        'normal_annual': normal['net_annual'],
        'monthly_saving': monthly_saving,
        'annual_saving': annual_saving,
        'impatriate_net_pct': imp_net_pct,
        'normal_net_pct': norm_net_pct
    }

def main_calculations(salaries):
    """Separate function for calculations to avoid the main loop issue"""
    
    results = []
    for salary in salaries:
        result = compare_scenarios(salary)
        results.append({
            'gross': salary,
            'impatriate_net': result['impatriate_monthly'],
            'normal_net': result['normal_monthly'],
            'saving': result['monthly_saving'],
            'impatriate_pct': result['impatriate_net_pct'],
            'normal_pct': result['normal_net_pct']
        })
    
    # Lean summary table
    print(f"\n\n{'='*80}")
    print("SUMMARY: NET PAY COMPARISON")
    print("="*80)
    print(f"{'Gross':<8} {'Monthly Net':<25} {'Net %':<15} {'Monthly'}")
    print(f"{'Annual':<8} {'Impatriate':<11} {'Normal':<11} {'Imp':<7} {'Norm':<7} {'Saving'}")
    print("-" * 80)
    
    for r in results:
        print(f"€{r['gross']:>6,.0f}  €{r['impatriate_net']:>9,.0f} €{r['normal_net']:>9,.0f}  {r['impatriate_pct']:>5.1f}% {r['normal_pct']:>5.1f}%  €{r['saving']:>7,.0f}")
    
    return results

def main():
    """Main calculation with common salary ranges"""
    
    print("🇮🇹 ITALY TAX CALCULATOR - TUSCANY REGION")
    print("Impatriate with Child vs Normal | Including Regional + Municipal Taxes")
    print("2025 rates | Tuscany regional tax up to 3.33% | Municipal ~0.8%")
    
    # Common salary ranges
    salaries = [80_000, 100_000, 120_000, 150_000, 180_000, 200_000, 250_000]
    
    results = main_calculations(salaries)
    
    print(f"\n💡 Key Points:")
    print(f"   • INPS: 9.19% up to €55,448, then 10.19% up to €120,607")
    print(f"   • With child: Only 40% of income (after INPS) is taxed")
    print(f"   • Without child: 100% of income (after INPS) is taxed")
    print(f"   • IRPEF brackets: 23% | 35% | 43%")
    print(f"   • Tuscany regional: 1.42%-3.33% (progressive)")
    print(f"   • Municipal tax: ~0.8% (varies by city)")

if __name__ == "__main__":
    main()