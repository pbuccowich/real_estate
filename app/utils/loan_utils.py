from app.datamodels import LoanInputs, LoanOutputs, FixedRates, PropertyInputs
import numpy_financial as npf
from typing import Tuple

def get_monthly_mortgage_payment(details: LoanInputs, rates: FixedRates, property_details: PropertyInputs, months_in: int) -> LoanOutputs:
    principle, interest, pmi = _get_pricipal_and_insurance(details, months_in)
    insurance_payment = _get_insurance_cost(property_details.home_value, rates.home_insurance_rate)
    tax_payment = _get_property_tax_cost(property_details.home_value, rates.property_tax_rate)
    monthly_payment = principle + interest + pmi + insurance_payment + tax_payment
    return LoanOutputs(
        monthly_payment=monthly_payment,
        principal_paid=principle,
        interest_paid=interest,
        tax_paid=tax_payment,
        insurance_paid=insurance_payment,
        pmi_paid=pmi
    )

def get_cash_to_close(details: LoanInputs, rates: FixedRates, initial_repairs: float = 0):
    down_payment = details.home_purchase_price * details.down_payment_percent
    closing_costs = details.home_purchase_price * rates.closing_cost_rate
    return down_payment + closing_costs + initial_repairs

def _get_pricipal_and_insurance(details: LoanInputs, months_in: int) -> Tuple[float, float, float]:
    loan_amount = details.home_purchase_price * (1.0 - details.down_payment_percent)
    total_months = details.loan_duration_years * 12
    monthly_rate = details.interest_rate / 12.0

    monthly_pi = -npf.pmt(monthly_rate, total_months, loan_amount)

    interest_paid = -npf.ipmt(monthly_rate, months_in, total_months, loan_amount)
    principal_paid = -npf.ppmt(monthly_rate, months_in, total_months, loan_amount)

    pmi_paid = 0.0
    if details.down_payment_percent < 0.20:
        prev_balance = -npf.fv(monthly_rate, months_in - 1, monthly_pi, -loan_amount)
        if prev_balance > details.home_purchase_price * 0.80:
            pmi_paid = (loan_amount * details.pmi_rate) / 12.0

    return (principal_paid, interest_paid, pmi_paid)

def _get_insurance_cost(home_value: float, insurance_rate: float) -> float:
    return (home_value * insurance_rate) / 12.0

def _get_property_tax_cost(assessed_value: float, tax_rate: float) -> float:
    return assessed_value * tax_rate / 12.0

