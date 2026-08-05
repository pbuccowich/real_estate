def calculate_annual_property_tax(
    annual_revenue: float,
    annual_deductible_costs: float,
    tax_rate: float,
    home_value: float,
    allow_depreciation: bool = True,
    building_value_percent: float = 0.80,
    depreciation_years: float = 27.5,
) -> float:

    annual_depreciation = 0.0
    if allow_depreciation and home_value > 0:
        building_value = home_value * building_value_percent
        annual_depreciation = building_value / depreciation_years

    taxable_income = annual_revenue - annual_deductible_costs - annual_depreciation

    return taxable_income * tax_rate

