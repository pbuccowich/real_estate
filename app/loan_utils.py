from datamodels import LoanInputs, LoanOutputs
import numpy_financial as npf

def get_monthly_payment(details: LoanInputs, months_in: int) -> LoanOutputs:
    loan_amount = details.home_purchase_price * (1.0 - details.down_payment_percent)
    total_months = details.loan_duration_years * 12
    monthly_rate = details.interest_rate / 12.0

    # Calculate fixed monthly principal + interest payment
    monthly_pi = -npf.pmt(monthly_rate, total_months, loan_amount)

    # Amortization breakdown for the specified month (1-indexed)
    interest_paid = -npf.ipmt(monthly_rate, months_in, total_months, loan_amount)
    principal_paid = -npf.ppmt(monthly_rate, months_in, total_months, loan_amount)

    pmi_paid = 0.0
    if details.down_payment_percent < 0.20:
        prev_balance = -npf.fv(monthly_rate, months_in - 1, monthly_pi, -loan_amount)
        if prev_balance > details.home_purchase_price * 0.80:
            pmi_paid = (loan_amount * details.pmi_rate) / 12.0

    return LoanOutputs(
        monthly_payment=monthly_pi + pmi_paid,
        principal_paid=principal_paid,
        interest_paid=interest_paid,
        pmi_paid=pmi_paid,
    )