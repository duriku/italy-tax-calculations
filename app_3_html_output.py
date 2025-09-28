#!/usr/bin/env python3
"""
Italy Tax Calculator with Rich HTML Export
Beautiful HTML tables for professional tax analysis
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.layout import Layout
from rich.columns import Columns
import datetime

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
        'taxable_base': taxable_base,
        'irpef_annual': irpef,
        'regional_annual': regional_tax,
        'municipal_annual': municipal_tax,
        'total_local_annual': total_local_tax,
        'total_tax': total_tax,
        'net_annual': net_annual,
        'net_monthly': net_monthly,
        'net_pct': net_annual / gross_annual * 100
    }

def create_detailed_table(gross_annual):
    """Create detailed comparison table for a specific salary"""
    
    # Calculate both scenarios
    impatriate = calculate_scenario(gross_annual, True)
    normal = calculate_scenario(gross_annual, False)
    
    # Create Rich table
    table = Table(
        title=f"Tax Breakdown for €{gross_annual:,.0f} Annual Gross",
        title_style="bold blue",
        show_header=True,
        header_style="bold white on blue",
        show_lines=True,
        expand=True
    )
    
    table.add_column("Item", style="bold cyan", width=20)
    table.add_column("Impatriate (Child)", style="bold green", justify="right", width=20)
    table.add_column("Normal Taxation", style="bold red", justify="right", width=20)
    table.add_column("Difference", style="bold yellow", justify="right", width=15)
    
    # Add rows with data
    rows = [
        ("Gross Annual", f"€{impatriate['gross_annual']:,.0f}", f"€{normal['gross_annual']:,.0f}", "€0"),
        ("INPS", f"€{impatriate['inps_annual']:,.0f}", f"€{normal['inps_annual']:,.0f}", "€0"),
        ("Taxable Base", f"€{impatriate['taxable_base']:,.0f}", f"€{normal['taxable_base']:,.0f}", 
         f"€{impatriate['taxable_base'] - normal['taxable_base']:,.0f}"),
        ("IRPEF", f"€{impatriate['irpef_annual']:,.0f}", f"€{normal['irpef_annual']:,.0f}",
         f"€{impatriate['irpef_annual'] - normal['irpef_annual']:,.0f}"),
        ("Regional Tax", f"€{impatriate['regional_annual']:,.0f}", f"€{normal['regional_annual']:,.0f}",
         f"€{impatriate['regional_annual'] - normal['regional_annual']:,.0f}"),
        ("Municipal Tax", f"€{impatriate['municipal_annual']:,.0f}", f"€{normal['municipal_annual']:,.0f}",
         f"€{impatriate['municipal_annual'] - normal['municipal_annual']:,.0f}"),
        ("Total Taxes", f"€{impatriate['total_tax']:,.0f}", f"€{normal['total_tax']:,.0f}",
         f"€{impatriate['total_tax'] - normal['total_tax']:,.0f}"),
        ("NET ANNUAL", f"€{impatriate['net_annual']:,.0f}", f"€{normal['net_annual']:,.0f}",
         f"€{impatriate['net_annual'] - normal['net_annual']:,.0f}"),
        ("NET MONTHLY", f"€{impatriate['net_monthly']:,.0f}", f"€{normal['net_monthly']:,.0f}",
         f"€{impatriate['net_monthly'] - normal['net_monthly']:,.0f}"),
        ("Net %", f"{impatriate['net_pct']:.1f}%", f"{normal['net_pct']:.1f}%",
         f"+{impatriate['net_pct'] - normal['net_pct']:.1f}%"),
    ]
    
    for row in rows:
        table.add_row(*row)
    
    return table

def create_summary_table(salaries):
    """Create summary table comparing all salaries"""
    
    table = Table(
        title="Summary: Monthly Net Pay Comparison",
        title_style="bold magenta",
        show_header=True,
        header_style="bold white on magenta",
        show_lines=True,
        expand=True
    )
    
    table.add_column("Gross Annual", style="bold white", justify="right")
    table.add_column("Impatriate Monthly", style="bold green", justify="right")
    table.add_column("Normal Monthly", style="bold red", justify="right")
    table.add_column("Monthly Saving", style="bold yellow", justify="right")
    table.add_column("Imp %", style="green", justify="right")
    table.add_column("Norm %", style="red", justify="right")
    table.add_column("Benefit", style="bold yellow", justify="right")
    
    for salary in salaries:
        impatriate = calculate_scenario(salary, True)
        normal = calculate_scenario(salary, False)
        
        saving = impatriate['net_monthly'] - normal['net_monthly']
        benefit_pct = (saving / normal['net_monthly']) * 100
        
        table.add_row(
            f"€{salary:,.0f}",
            f"€{impatriate['net_monthly']:,.0f}",
            f"€{normal['net_monthly']:,.0f}",
            f"€{saving:,.0f}",
            f"{impatriate['net_pct']:.1f}%",
            f"{normal['net_pct']:.1f}%",
            f"+{benefit_pct:.1f}%"
        )
    
    return table

def create_key_points_panel():
    """Create informational panel with key points"""
    
    key_points = """• INPS: 9.19% up to €55,448, then 10.19% up to €120,607
• With child: Only 40% of income (after INPS) is taxed
• Without child: 100% of income (after INPS) is taxed  
• IRPEF brackets: 23% | 35% | 43%
• Tuscany regional: 1.42%-3.33% (progressive)
• Municipal tax: ~0.8% (varies by city)"""

    return Panel(
        key_points,
        title="🔑 Key Parameters (2025)",
        title_align="left",
        border_style="blue",
        padding=(1, 2)
    )

def generate_html_report():
    """Generate complete HTML report"""
    
    # Create console for HTML export
    console = Console(record=True, width=120)
    
    # Header
    header_text = Text("🇮🇹 ITALY TAX CALCULATOR - TUSCANY REGION", style="bold blue")
    subtitle_text = Text("Impatriate with Child vs Normal | 2025 Tax Analysis", style="italic")
    console.print(header_text, justify="center")
    console.print(subtitle_text, justify="center")
    console.print()
    
    # Key points panel
    console.print(create_key_points_panel())
    console.print()
    
    # Detailed breakdowns for key salaries
    key_salaries = [100_000, 150_000, 200_000]
    
    for salary in key_salaries:
        table = create_detailed_table(salary)
        console.print(table)
        console.print()
    
    # Summary table
    all_salaries = [80_000, 100_000, 120_000, 150_000, 180_000, 200_000, 250_000]
    summary_table = create_summary_table(all_salaries)
    console.print(summary_table)
    console.print()
    
    # Footer
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    footer_text = Text(f"Generated on {timestamp}", style="dim italic")
    console.print(footer_text, justify="center")
    
    # Export to HTML
    html_content = console.export_html(inline_styles=True)
    
    # Custom CSS enhancements
    enhanced_html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Italy Tax Calculator - Tuscany Analysis</title>
        <style>
            body {{
                font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                margin: 0;
                padding: 20px;
                min-height: 100vh;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                background: rgba(255, 255, 255, 0.95);
                border-radius: 15px;
                padding: 30px;
                box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                backdrop-filter: blur(10px);
            }}
            pre {{
                background: transparent !important;
                margin: 0;
                padding: 0;
            }}
            .r1 {{ background: rgba(255, 255, 255, 0.8) !important; }}
            .r2 {{ background: rgba(248, 249, 250, 0.8) !important; }}
        </style>
    </head>
    <body>
        <div class="container">
            {html_content.split('<body')[1].split('</body>')[0]}
        </div>
    </body>
    </html>
    """
    
    return enhanced_html

def main():
    """Main function - generates both console output and HTML file"""
    
    # Generate console output
    print("🇮🇹 ITALY TAX CALCULATOR - TUSCANY REGION")
    print("Generating HTML report...")
    
    # Generate and save HTML report
    html_content = generate_html_report()
    
    filename = f"italy_tax_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✅ HTML report generated: {filename}")
    print(f"📊 Open the file in your browser to view the professional tax analysis!")
    
    # Also show a quick summary in console
    console = Console()
    salaries = [80_000, 100_000, 120_000, 150_000, 180_000, 200_000, 250_000]
    summary_table = create_summary_table(salaries)
    console.print("\nQuick Summary:")
    console.print(summary_table)

if __name__ == "__main__":
    # Install Rich if not available: pip install rich
    main()