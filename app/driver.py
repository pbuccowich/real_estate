import random
import copy
import numpy as np
from app.datamodels import LoanInputs, PropertyInputs, FixedRates
from app.utils.loan_utils import get_monthly_mortgage_payment, get_cash_to_close
from app.utils.cost_utils import get_estimated_monthly_costs
from app.utils.tax_utils import get_annual_tax_burden

def calculate_monthly_snapshot(
    month_index: int,
    property_details: PropertyInputs,
    loan_details: LoanInputs,
    fixed_rates: FixedRates,
    initial_cash_in: float,
    cumulative_principal: float,
    start_home_value: float,
    annual_appreciation: float,
) -> dict:
    """Calculate cash flow, wealth gains, deductible expenses, and equity for a single month."""
    months_in = month_index + 1
    is_vacant = bool(random.random() <= fixed_rates.vacancy_rate)

    mortgage = get_monthly_mortgage_payment(
        details=loan_details,
        rates=fixed_rates,
        property_details=property_details,
        months_in=months_in,
    )
    est_monthly_costs = get_estimated_monthly_costs(
        details=property_details, rates=fixed_rates, is_turnover=is_vacant
    )

    rent = property_details.monthly_rent if not is_vacant else 0.0
    monthly_appreciation = annual_appreciation / 12.0
    month_in_year = month_index % 12

    # Costs and revenue
    cash_cost = est_monthly_costs + mortgage.monthly_payment
    cash_revenue = rent
    net_cash_flow = cash_revenue - cash_cost

    # Wealth metrics
    new_cumulative_principal = cumulative_principal + mortgage.principal_paid
    prorated_appreciation = monthly_appreciation * (month_in_year + 1)
    running_equity = (
        initial_cash_in + new_cumulative_principal + prorated_appreciation
    )
    monthly_wealth_gain = (
        net_cash_flow + mortgage.principal_paid + monthly_appreciation
    )

    # Tax deductible tracking
    deductible_expense = (
        mortgage.interest_paid
        + mortgage.tax_paid
        + mortgage.insurance_paid
        + mortgage.pmi_paid
        + est_monthly_costs
    )

    return {
        "cash_cost": cash_cost,
        "cash_revenue": cash_revenue,
        "monthly_wealth_gain": monthly_wealth_gain,
        "running_equity": running_equity,
        "new_cumulative_principal": new_cumulative_principal,
        "deductible_expense": deductible_expense,
        "rent_received": rent,
    }


def apply_annual_tax_adjustments(
    cash_cost: list[float],
    cash_revenue: list[float],
    wealth_gain: list[float],
    year: int,
    annual_revenue: float,
    annual_deductible: float,
    fixed_rates: FixedRates,
    home_value: float,
) -> None:
    """Calculate annual tax liability and adjust monthly streams in-place."""
    tax_burden = get_annual_tax_burden(
        annual_revenue=annual_revenue,
        annual_deductible_costs=annual_deductible,
        tax_rate=fixed_rates.income_tax_rate,
        home_value=home_value,
        allow_depreciation=True,
    )

    year_slice = slice(year * 12, (year + 1) * 12)
    monthly_tax = tax_burden / 12.0

    if tax_burden > 0:
        cash_cost[year_slice] = [x + monthly_tax for x in cash_cost[year_slice]]
        wealth_gain[year_slice] = [
            x - monthly_tax for x in wealth_gain[year_slice]
        ]
    else:
        tax_benefit = -monthly_tax
        cash_revenue[year_slice] = [
            x + tax_benefit for x in cash_revenue[year_slice]
        ]
        wealth_gain[year_slice] = [
            x + tax_benefit for x in wealth_gain[year_slice]
        ]

def get_yoy_roi(
    revenue_per_month: list[float],
    cost_per_month: list[float],
    cash_in: list[float],
) -> list[float]:
    n = len(revenue_per_month)
    if not (len(cost_per_month) == n == len(cash_in)):
        raise ValueError("All input lists must have the exact same length.")

    if n < 12:
        return []

    yoy_roi = []
    for i in range(11, n):
        # Trailing 12-month net profit (revenue - costs)
        t12_net_profit = sum(revenue_per_month[i - 11 : i + 1]) - sum(
            cost_per_month[i - 11 : i + 1]
        )

        current_invested = cash_in[i]
        roi = t12_net_profit / current_invested if current_invested > 0 else 0.0
        yoy_roi.append(roi)

    return yoy_roi

def simulate_property_performance(
    holding_years: int,
    cash_in: float,
    property_details: PropertyInputs,
    loan_details: LoanInputs,
    fixed_rates: FixedRates,
) -> dict[str, list[float]]:
    """Run the multi-year investment simulation and return cash-flow and equity streams."""
    total_months = holding_years * 12

    cash_revenue = [0.0] * total_months
    cash_cost = [0.0] * total_months
    static_cash_in = [cash_in] * total_months

    wealth_gain_per_month = [0.0] * total_months
    running_equity = [0.0] * total_months

    cumulative_principal = 0.0

    for year in range(holding_years):
        annual_revenue = 0.0
        annual_deductible_expenses = 0.0

        start_home_value = property_details.home_value
        end_home_value = start_home_value * (
            1 + property_details.appreciation_rate
        )
        annual_appreciation = end_home_value - start_home_value

        for month in range(12):
            idx = year * 12 + month
            snapshot = calculate_monthly_snapshot(
                month_index=idx,
                property_details=property_details,
                loan_details=loan_details,
                fixed_rates=fixed_rates,
                initial_cash_in=cash_in,
                cumulative_principal=cumulative_principal,
                start_home_value=start_home_value,
                annual_appreciation=annual_appreciation,
            )

            cumulative_principal = snapshot["new_cumulative_principal"]
            cash_cost[idx] = snapshot["cash_cost"]
            cash_revenue[idx] = snapshot["cash_revenue"]
            wealth_gain_per_month[idx] = snapshot["monthly_wealth_gain"]
            running_equity[idx] = snapshot["running_equity"]

            annual_deductible_expenses += snapshot["deductible_expense"]
            annual_revenue += snapshot["rent_received"]

        apply_annual_tax_adjustments(
            cash_cost=cash_cost,
            cash_revenue=cash_revenue,
            wealth_gain=wealth_gain_per_month,
            year=year,
            annual_revenue=annual_revenue,
            annual_deductible=annual_deductible_expenses,
            fixed_rates=fixed_rates,
            home_value=property_details.home_value,
        )

        # Update property compounding
        property_details.home_value = end_home_value
        property_details.monthly_rent *= (
            1 + property_details.rent_appreciation_rate
        )

    return {
        "cash_revenue": cash_revenue,
        "cash_cost": cash_cost,
        "static_cash_in": static_cash_in,
        "wealth_gain_per_month": wealth_gain_per_month,
        "running_equity": running_equity,
    }

def run_monte_carlo_simulation(
    n_simulations: int,
    holding_years: int,
    property_details: PropertyInputs,
    loan_details: LoanInputs,
    fixed_rates: FixedRates,
    initial_repairs: float = 0.0,
) -> dict[str, list[float]]:
    """Runs N simulations of real estate performance and returns averaged metrics."""
    cash_in = get_cash_to_close(
        details=loan_details, rates=fixed_rates, initial_repairs=initial_repairs
    )

    coc_roi_runs = []
    roe_roi_runs = []
    cash_flow_profit_runs = []
    wealth_gain_profit_runs = []

    for _ in range(n_simulations):
        # Deepcopy to prevent mutated state (appreciation/rent updates) from carrying over
        prop_copy = copy.deepcopy(property_details)

        data = simulate_property_performance(
            holding_years=holding_years,
            cash_in=cash_in,
            property_details=prop_copy,
            loan_details=loan_details,
            fixed_rates=fixed_rates,
        )

        coc_roi = get_yoy_roi(
            data["cash_revenue"], data["cash_cost"], data["static_cash_in"]
        )
        roe_roi = get_yoy_roi(
            data["wealth_gain_per_month"],
            [0.0] * len(data["wealth_gain_per_month"]),
            data["running_equity"],
        )
        cash_flow_profit = [
            rev - cost for rev, cost in zip(data["cash_revenue"], data["cash_cost"])
        ]
        wealth_gain_profit = data["wealth_gain_per_month"]

        coc_roi_runs.append(coc_roi)
        roe_roi_runs.append(roe_roi)
        cash_flow_profit_runs.append(cash_flow_profit)
        wealth_gain_profit_runs.append(wealth_gain_profit)

    return {
        "avg_coc_roi": np.mean(coc_roi_runs, axis=0).tolist(),
        "avg_roe_roi": np.mean(roe_roi_runs, axis=0).tolist(),
        "avg_cash_flow_profit": np.mean(cash_flow_profit_runs, axis=0).tolist(),
        "avg_wealth_gain_profit": np.mean(wealth_gain_profit_runs, axis=0).tolist(),
    }