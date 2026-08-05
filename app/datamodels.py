from dataclasses import dataclass
@dataclass
class FixedRates:
    annual_hoa_rate: float = 0.0055
    vacancy_rate: float = 0.07
    repairs_rate: float = 0.05
    capex_rate: float = 0.05
    closing_cost_rate: float = 0.015
    management_rate: float = 0.10
    management_turnover_rate: float = 0.15
    home_insurance_rate: float = 0.005
    income_tax_rate: float = 0.24

@dataclass
class PropertyInputs:
    home_cost: float
    monthly_rent: float
    property_tax_rate: float = 0.0226
    appreciation_rate: float = 0.03
    rent_appreciation_rate: float = 0.03


@dataclass
class LoanInputs:
    loan_duration_years: int
    down_payment_percent: float
    interest_rate: float
    pmi_rate: float = 0.05

@dataclass
class LoanOutputs:
    monthly_payment: float
    principal_paid: float
    interest_paid: float
    pmi_paid: float = 0.0