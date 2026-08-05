from app.datamodels import FixedRates, PropertyInputs

def get_estimated_monthly_costs(details: PropertyInputs, rates: FixedRates, is_turnover: bool) -> float:
    hoa_fee = _get_hoa_fees(details.home_value, rates.annual_hoa_rate)
    repairs_cost = _get_repairs_cost(details.monthly_rent, rates.repairs_rate)
    capex_cost = _get_capex_cost(details.monthly_rent, rates.capex_rate)
    management_fee = _get_management_cost(details.monthly_rent, rates.management_rate, is_turnover, rates.management_turnover_rate)
    return hoa_fee + repairs_cost + capex_cost + management_fee

def _get_hoa_fees(home_value: float, hoa_percentage: float):
    monthly_fees = home_value * hoa_percentage / 12
    return monthly_fees

def _get_repairs_cost(rent: float, repairs_percentage: float):
    return rent * repairs_percentage

def _get_capex_cost(rent: float, capex_percentage: float):
    return rent * capex_percentage

def _get_management_cost(rent: float, management_percentage: float, is_turnover: bool, turnover_percentage: float):
    if is_turnover:
        return rent * turnover_percentage
    return rent * management_percentage