
from datamodels import FixedRates, PropertyInputs, LoanInputs
from typing import Dict, Any
import numpy as np

class RealEstateAnalyzer:
    def __init__(self, property_inputs: PropertyInputs, rates: FixedRates):
        self.prop = property_inputs
        self.rates = rates

    def calculate_monthly_pi(self, loan: LoanInputs, principal: float) -> float:
        if loan.interest_rate == 0:
            return principal / (loan.loan_duration_years * 12)
        r = loan.interest_rate / 12
        n = loan.loan_duration_years * 12
        return principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

    def _get_monthly_projections(
        self, loan: LoanInputs, months: int
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        p, r = self.prop, self.rates
        months_arr = np.arange(1, months + 1)
        years_arr = (months_arr - 1) // 12

        rent_v = p.monthly_rent * (1 + p.rent_appreciation_rate) ** years_arr
        home_val_v = p.home_cost * (1 + p.appreciation_rate) ** (
            months_arr / 12
        )

        fixed_exp_m = (
            p.home_cost
            * (p.property_tax_rate + r.home_insurance_rate + r.annual_hoa_rate)
            / 12
        )
        var_rate = (
            r.vacancy_rate
            + r.repairs_rate
            + r.capex_rate
            + r.management_rate
            + r.management_turnover_rate
        )
        op_expenses_m = fixed_exp_m + (rent_v * var_rate)

        return rent_v, home_val_v, rent_v - op_expenses_m

    def _generate_amortization(
        self, loan: LoanInputs, principal: float, months: int
    ) -> tuple[np.ndarray, np.ndarray, float]:
        monthly_pi = self.calculate_monthly_pi(loan, principal)
        monthly_r = loan.interest_rate / 12

        interest_paid = np.zeros(months)
        principal_paid = np.zeros(months)
        balance = principal

        for m in range(months):
            i_pay = balance * monthly_r
            p_pay = monthly_pi - i_pay
            interest_paid[m] = i_pay
            principal_paid[m] = p_pay
            balance -= p_pay

        return interest_paid, principal_paid, balance

    def _calculate_tax_savings(
        self, noi_m: np.ndarray, interest_paid: np.ndarray
    ) -> np.ndarray:
        building_value = self.prop.home_cost * 0.80
        monthly_depreciation = (building_value / 27.5) / 12
        taxable_income_m = noi_m - interest_paid - monthly_depreciation
        return -taxable_income_m * self.rates.income_tax_rate

    def evaluate_run(
        self, loan: LoanInputs, hold_years: int = 10
    ) -> Dict[str, Any]:
        p, r = self.prop, self.rates
        months = hold_years * 12

        # Initial Outlay & Amortization
        down_payment = p.home_cost * loan.down_payment_percent
        initial_investment = down_payment + (p.home_cost * r.closing_cost_rate)
        loan_principal = p.home_cost - down_payment

        monthly_pi = self.calculate_monthly_pi(loan, loan_principal)
        rent_v, home_val_v, noi_m = self._get_monthly_projections(
            loan, months
        )
        interest_paid, principal_paid, final_balance = (
            self._generate_amortization(loan, loan_principal, months)
        )

        # Financial Metrics
        cash_flow_m = noi_m - monthly_pi
        tax_savings_m = self._calculate_tax_savings(noi_m, interest_paid)

        final_home_val = home_val_v[-1]
        equity_at_sale = final_home_val - final_balance - (final_home_val * 0.06)

        total_cash_flow = np.sum(cash_flow_m)
        total_tax_benefits = np.sum(tax_savings_m)

        net_profit = (
            total_cash_flow
            + equity_at_sale
            + total_tax_benefits
            - initial_investment
        )
        total_roi = (net_profit / initial_investment) * 100
        annualized_roi = (((1 + (total_roi / 100)) ** (1 / hold_years)) - 1) * 100

        return {
            "initial_investment": initial_investment,
            "monthly_cash_flow_year_1": np.mean(cash_flow_m[:12]),
            "total_cash_flow": total_cash_flow,
            "principal_paydown": np.sum(principal_paid),
            "tax_benefits": total_tax_benefits,
            "equity_at_sale": equity_at_sale,
            "total_roi_pct": total_roi,
            "annualized_roi_pct": annualized_roi,
            "loan_params": loan,
        }