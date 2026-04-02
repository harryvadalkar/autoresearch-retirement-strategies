"""
prepare.py — Paper 2: Enhanced Monte Carlo Engine
===================================================
Key differences from Paper 1:
- Historical S&P 500 / US Aggregate Bond returns (1928-2024)
- Required Minimum Distribution (RMD) schedules
- Roth conversion mechanics
- Dual account structure (tax-deferred + Roth)
- Enhanced composite metric with spending utility
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Callable, Dict
import time

# ============================================================================
# CONSTANTS
# ============================================================================

RANDOM_SEED = 42
N_SIMULATIONS = 2000
RETIREMENT_HORIZON = 30
INITIAL_PORTFOLIO = 1_000_000  # total across all accounts
INITIAL_ROTH_SHARE = 0.15       # 15% in Roth, 85% tax-deferred (typical)
ANNUAL_SPENDING_TARGET = 45_000
RETIREMENT_AGE = 65

# Historical annual returns 1928-2024 (S&P 500 total return, US 10yr bonds, CPI)
# Sources: Damodaran/NYU Stern, Shiller, FRED
HIST_STOCK_RETURNS = np.array([
    0.4381, -0.0830, -0.2512, -0.4384, -0.0864, 0.4998, -0.0119, 0.4674,
    0.3194, -0.3534, 0.2928, -0.0110, -0.1067, -0.1277, 0.1943, 0.2506,
    0.1936, 0.3607, -0.0843, 0.0548, -0.0065, 0.1830, 0.3081, 0.2368,
    0.1862, -0.0099, 0.5256, 0.3260, 0.0744, -0.1046, 0.4372, 0.1206,
    0.0034, 0.2664, -0.0881, 0.2261, 0.1642, 0.1240, -0.0997, 0.2380,
    0.1081, -0.0850, 0.0401, 0.1431, 0.1898, -0.1469, -0.2647, 0.3723,
    0.2384, -0.0718, 0.0656, 0.1844, 0.3242, -0.0491, 0.2155, 0.2256,
    0.0627, 0.3173, 0.1867, 0.0525, 0.1661, 0.3169, -0.0310, 0.3047,
    0.0762, 0.1008, 0.0132, 0.3758, 0.2296, 0.3336, 0.2858, 0.2104,
    -0.0910, -0.1189, -0.2210, 0.2889, 0.1088, 0.0491, 0.1579, 0.0549,
    -0.3700, 0.2646, 0.1506, 0.0211, 0.1600, 0.3239, 0.1369, 0.0138,
    0.1196, 0.2183, -0.0423, 0.3149, 0.1840, 0.2861, -0.1830, 0.2837,
    0.2559,
])  # 1928-2024 (97 years)

HIST_BOND_RETURNS = np.array([
    0.0084, 0.0420, 0.0454, -0.0256, 0.0884, 0.0197, 0.0741, 0.0489,
    0.0551, 0.0102, 0.0480, 0.0443, 0.0529, 0.0350, 0.0292, 0.0208,
    0.0233, 0.0313, 0.0092, -0.0210, 0.0357, 0.0418, 0.0000, -0.0039,
    0.0229, 0.0368, 0.0113, -0.0195, 0.0686, 0.0757, -0.0196, -0.0046,
    0.1175, 0.0069, 0.0290, 0.0356, 0.0321, 0.0021, -0.0165, 0.0926,
    -0.0050, 0.1675, 0.0979, -0.0114, 0.1101, 0.0523, -0.0074, 0.1692,
    0.0270, -0.0067, 0.0118, 0.0189, 0.0896, 0.1800, 0.0296, 0.1473,
    0.0990, -0.0804, 0.1621, 0.0806, -0.0124, 0.1036, 0.0816, 0.0968,
    0.1430, 0.1970, -0.0925, 0.1000, 0.0840, 0.1710, 0.0959, 0.0130,
    0.0110, 0.0540, 0.1550, 0.0310, 0.0455, 0.1530, 0.2010, 0.0124,
    0.2025, -0.1112, 0.0846, 0.1604, 0.0297, -0.0917, 0.1075, 0.0089,
    0.0028, -0.0002, 0.0964, -0.1146, 0.0340, 0.0588, -0.0817, 0.0244,
    0.0150,
])  # 1928-2024 (97 years)

HIST_INFLATION = np.array([
    -0.0116, 0.0058, -0.0640, -0.0932, -0.1027, 0.0076, 0.0203, 0.0299,
    0.0146, 0.0288, -0.0178, 0.0000, 0.0096, 0.0972, 0.0929, 0.0316,
    0.0211, 0.0233, 0.1880, 0.0871, 0.0271, -0.0180, 0.0579, 0.0600,
    0.0036, 0.0080, -0.0074, 0.0037, 0.0286, 0.0302, 0.0176, 0.0146,
    0.0107, 0.0167, 0.0120, 0.0165, 0.0268, 0.0272, 0.0414, 0.0529,
    0.0436, 0.0349, 0.0331, 0.0587, 0.1100, 0.0907, 0.1324, 0.0858,
    0.0387, 0.0380, 0.0390, 0.0381, 0.0327, 0.0429, 0.0360, 0.0119,
    0.0440, 0.0461, 0.0612, 0.0306, 0.0290, 0.0275, 0.0267, 0.0254,
    0.0332, 0.0170, 0.0159, 0.0268, 0.0339, 0.0255, 0.0164, 0.0270,
    0.0254, 0.0332, 0.0119, 0.0238, 0.0344, 0.0326, 0.0028, 0.0214,
    0.0385, -0.0036, 0.0163, 0.0312, 0.0209, 0.0146, 0.0076, 0.0073,
    0.0207, 0.0242, 0.0181, 0.0123, 0.0470, 0.0800, 0.0440, 0.0258,
    0.0290,
])  # 1928-2024 (97 years)

# RMD Uniform Lifetime Table (IRS, effective 2024+)
# Maps age to distribution period
RMD_TABLE = {
    72: 27.4, 73: 26.5, 74: 25.5, 75: 24.6, 76: 23.7, 77: 22.9,
    78: 22.0, 79: 21.1, 80: 20.2, 81: 19.4, 82: 18.5, 83: 17.7,
    84: 16.8, 85: 16.0, 86: 15.2, 87: 14.4, 88: 13.7, 89: 12.9,
    90: 12.2, 91: 11.5, 92: 10.8, 93: 10.1, 94: 9.5, 95: 8.9,
    96: 8.4, 97: 7.8, 98: 7.3, 99: 6.8, 100: 6.4,
}

# Tax brackets 2026 (single filer)
TAX_BRACKETS = [
    (11_600, 0.10), (47_150, 0.12), (100_525, 0.22),
    (191_950, 0.24), (243_725, 0.32), (609_350, 0.35),
    (float('inf'), 0.37),
]
STANDARD_DEDUCTION = 15_700
SOCIAL_SECURITY_FRA = 67
SS_MONTHLY_FRA = 2_200  # slightly higher for Paper 2 scenario

# ============================================================================
# RETURN GENERATION — BOOTSTRAP FROM HISTORICAL DATA
# ============================================================================

def generate_return_scenarios(n_sims, n_years, seed=RANDOM_SEED):
    """Bootstrap correlated returns from historical data (1928-2024).
    Each simulation year draws a random historical year, preserving the
    stock-bond-inflation correlation structure within each year."""
    rng = np.random.default_rng(seed)
    n_hist = len(HIST_STOCK_RETURNS)

    # Draw random year indices
    indices = rng.integers(0, n_hist, size=(n_sims, n_years))

    stock_returns = HIST_STOCK_RETURNS[indices]
    bond_returns = HIST_BOND_RETURNS[indices]
    inflation = HIST_INFLATION[indices]

    return {
        'stock_returns': stock_returns,
        'bond_returns': bond_returns,
        'inflation': inflation,
        'n_sims': n_sims,
        'n_years': n_years,
    }


# ============================================================================
# SOCIAL SECURITY (two-tier SSA formula)
# ============================================================================

def calculate_ss_annual(claiming_age):
    claiming_age = int(np.clip(claiming_age, 62, 70))
    monthly = SS_MONTHLY_FRA
    if claiming_age < SOCIAL_SECURITY_FRA:
        months_early = (SOCIAL_SECURITY_FRA - claiming_age) * 12
        if months_early <= 36:
            reduction = months_early * (5/9) / 100
        else:
            reduction = 36 * (5/9) / 100 + (months_early - 36) * (5/12) / 100
        monthly *= (1 - reduction)
    elif claiming_age > SOCIAL_SECURITY_FRA:
        months_late = (claiming_age - SOCIAL_SECURITY_FRA) * 12
        monthly *= (1 + months_late * (2/3) / 100)
    return monthly * 12


# ============================================================================
# TAX CALCULATOR
# ============================================================================

def calculate_federal_tax(taxable_income):
    if taxable_income <= 0:
        return 0.0
    agi = max(0, taxable_income - STANDARD_DEDUCTION)
    tax = 0.0
    prev = 0
    for limit, rate in TAX_BRACKETS:
        bracket = min(agi, limit) - prev
        if bracket > 0:
            tax += bracket * rate
        prev = limit
        if agi <= limit:
            break
    return tax


def calculate_rmd(age, trad_balance):
    """Calculate Required Minimum Distribution."""
    if age < 73:  # SECURE 2.0: RMDs start at 73
        return 0.0
    period = RMD_TABLE.get(age, max(6.4, 27.4 - (age - 72) * 0.9))
    return trad_balance / period


# ============================================================================
# SPENDING UTILITY FUNCTION
# ============================================================================

def spending_utility(actual, target):
    """CRRA-style utility: captures diminishing returns above target
    and increasing pain below target. Ratio > 1 gives modest bonus;
    ratio < 1 gives concave penalty (ratio^0.8) — continuous everywhere."""
    ratio = actual / target if target > 0 else 0
    if ratio >= 1.0:
        return 1.0 + 0.1 * np.log(ratio)  # mild bonus for overspend
    else:
        return ratio ** 0.8  # single continuous formula for all underspending


# ============================================================================
# CORE EVALUATION
# ============================================================================

@dataclass
class SimulationResult:
    survival_rate: float
    mean_spending_utility: float
    mean_spending_ratio: float
    worst_5pct_utility: float
    worst_5pct_spending: float
    spending_shortfall_years: float
    median_terminal_wealth: float
    mean_roth_conversions: float
    spending_volatility: float
    composite_score: float
    raw_data: Dict = field(default_factory=dict)


def evaluate_strategy(strategy_fn, scenarios,
                      initial_portfolio=INITIAL_PORTFOLIO,
                      spending_target=ANNUAL_SPENDING_TARGET,
                      retirement_age=RETIREMENT_AGE):
    """
    Evaluate strategy across all Monte Carlo scenarios.
    
    Strategy signature:
    strategy_fn(year, trad_balance, roth_balance, spending_target,
                cumulative_inflation, stock_return_last, bond_return_last,
                ss_income, rmd_amount, age, state)
    -> (withdrawal_from_trad, withdrawal_from_roth, roth_conversion,
        equity_allocation, ss_claiming_age_if_year0)
    """
    n_sims = scenarios['n_sims']
    n_years = scenarios['n_years']
    stock_returns = scenarios['stock_returns']
    bond_returns = scenarios['bond_returns']
    inflation = scenarios['inflation']

    # Dual account structure
    trad_balance = np.full(n_sims, initial_portfolio * (1 - INITIAL_ROTH_SHARE))
    roth_balance = np.full(n_sims, initial_portfolio * INITIAL_ROTH_SHARE)
    actual_spending = np.zeros((n_sims, n_years))
    utilities = np.zeros((n_sims, n_years))
    depleted = np.zeros(n_sims, dtype=bool)
    roth_conversions_total = np.zeros(n_sims)
    terminal_wealth = np.zeros(n_sims)

    states = [dict() for _ in range(n_sims)]

    for year in range(n_years):
        age = retirement_age + year
        cumul_infl = np.prod(1 + inflation[:, :max(1, year)], axis=1) if year > 0 else np.ones(n_sims)
        infl_target = spending_target * cumul_infl

        for sim in range(n_sims):
            if depleted[sim]:
                actual_spending[sim, year] = 0.0
                utilities[sim, year] = spending_utility(0, infl_target[sim])
                continue

            tb = trad_balance[sim]
            rb = roth_balance[sim]
            total = tb + rb

            if total <= 0:
                depleted[sim] = True
                actual_spending[sim, year] = 0.0
                utilities[sim, year] = spending_utility(0, infl_target[sim])
                continue

            # SS income
            ss_age = states[sim].get('ss_claiming_age', 67)
            ss_income = calculate_ss_annual(ss_age) * cumul_infl[sim] if age >= ss_age else 0.0

            # RMD
            rmd = calculate_rmd(age, tb)

            sr_last = stock_returns[sim, year-1] if year > 0 else 0.0
            br_last = bond_returns[sim, year-1] if year > 0 else 0.0

            try:
                trad_wd, roth_wd, roth_conv, eq_alloc = strategy_fn(
                    year=year, trad_balance=tb, roth_balance=rb,
                    spending_target=infl_target[sim],
                    cumulative_inflation=cumul_infl[sim],
                    stock_return_last=sr_last, bond_return_last=br_last,
                    ss_income=ss_income, rmd_amount=rmd, age=age,
                    state=states[sim],
                )
            except Exception:
                trad_wd = max(rmd, infl_target[sim] - ss_income)
                roth_wd = 0
                roth_conv = 0
                eq_alloc = 0.5

            # Enforce RMD minimum
            trad_wd = max(trad_wd, rmd)
            # Clamp withdrawals
            trad_wd = min(trad_wd, tb)
            roth_wd = min(roth_wd, rb)
            roth_conv = max(0, min(roth_conv, tb - trad_wd))  # can't convert more than remaining
            eq_alloc = float(np.clip(eq_alloc, 0.0, 1.0))

            # Tax on traditional withdrawal + Roth conversion + SS
            taxable = trad_wd + roth_conv + ss_income * 0.85
            tax = calculate_federal_tax(taxable)

            # Spending = trad withdrawal + roth withdrawal + SS - tax
            # Tax comes out of the traditional withdrawal
            net_from_trad = trad_wd - tax
            total_spending = max(0, net_from_trad + roth_wd + ss_income)
            actual_spending[sim, year] = total_spending
            utilities[sim, year] = spending_utility(total_spending, infl_target[sim])

            # Update balances
            tb_after = tb - trad_wd - roth_conv
            rb_after = rb - roth_wd + roth_conv  # conversion moves $ from trad to roth
            roth_conversions_total[sim] += roth_conv

            # Grow portfolios
            sr = stock_returns[sim, year]
            br = bond_returns[sim, year]

            tb_stock = tb_after * eq_alloc * (1 + sr)
            tb_bond = tb_after * (1 - eq_alloc) * (1 + br)
            trad_balance[sim] = max(0, tb_stock + tb_bond)

            rb_stock = rb_after * eq_alloc * (1 + sr)
            rb_bond = rb_after * (1 - eq_alloc) * (1 + br)
            roth_balance[sim] = max(0, rb_stock + rb_bond)

        terminal_wealth = trad_balance + roth_balance

    # ========================================================================
    # METRICS
    # ========================================================================
    survival = terminal_wealth > 0
    survival_rate = np.mean(survival)

    # Build targets_matrix matching simulation: year 0 = base, year k = base × prod(1+infl[0..k-1])
    cumul_infl_shifted = np.ones((n_sims, n_years))
    if n_years > 1:
        cumul_infl_shifted[:, 1:] = np.cumprod(1 + inflation[:, :-1], axis=1)
    targets_matrix = spending_target * cumul_infl_shifted
    spending_ratios = np.where(targets_matrix > 0, actual_spending / targets_matrix, 0)
    mean_spending_ratio = np.mean(spending_ratios)

    mean_utility = np.mean(utilities)

    # Worst 5%
    sim_mean_utility = np.mean(utilities, axis=1)
    sorted_util = np.sort(sim_mean_utility)
    w5_idx = max(1, int(0.05 * n_sims))
    worst_5pct_utility = np.mean(sorted_util[:w5_idx])

    sim_mean_spending = np.mean(spending_ratios, axis=1)
    sorted_spend = np.sort(sim_mean_spending)
    worst_5pct_spending = np.mean(sorted_spend[:w5_idx])

    shortfall = spending_ratios < 0.80
    shortfall_years = np.mean(np.sum(shortfall, axis=1))

    spending_changes = np.diff(actual_spending, axis=1)
    spending_vol = np.mean(np.std(spending_changes, axis=1))

    # ========================================================================
    # COMPOSITE SCORE — Paper 2 uses spending utility more heavily
    # ========================================================================
    composite = (
        0.25 * survival_rate +
        0.30 * min(1.0, mean_utility) +
        0.20 * min(1.0, worst_5pct_utility / 0.7) +
        0.10 * max(0, 1.0 - shortfall_years / n_years) +
        0.10 * max(0, 1.0 - spending_vol / spending_target) +
        0.05 * min(1.0, mean_spending_ratio)
    )

    return SimulationResult(
        survival_rate=float(survival_rate),
        mean_spending_utility=float(mean_utility),
        mean_spending_ratio=float(mean_spending_ratio),
        worst_5pct_utility=float(worst_5pct_utility),
        worst_5pct_spending=float(worst_5pct_spending),
        spending_shortfall_years=float(shortfall_years),
        median_terminal_wealth=float(np.median(terminal_wealth)),
        mean_roth_conversions=float(np.mean(roth_conversions_total)),
        spending_volatility=float(spending_vol),
        composite_score=float(composite),
    )


def run_experiment(strategy_fn, name, scenarios):
    start = time.time()
    result = evaluate_strategy(strategy_fn, scenarios)
    elapsed = time.time() - start
    return {
        'name': name,
        'composite': result.composite_score,
        'survival': result.survival_rate,
        'utility': result.mean_spending_utility,
        'spending': result.mean_spending_ratio,
        'worst5_util': result.worst_5pct_utility,
        'worst5_spend': result.worst_5pct_spending,
        'shortfall_yrs': result.spending_shortfall_years,
        'med_terminal': result.median_terminal_wealth,
        'roth_conv': result.mean_roth_conversions,
        'spend_vol': result.spending_volatility,
        'elapsed': elapsed,
    }


if __name__ == "__main__":
    print("Historical data loaded:")
    print(f"  Stock returns: {len(HIST_STOCK_RETURNS)} years (1928-2024)")
    print(f"  Mean stock: {np.mean(HIST_STOCK_RETURNS):.4f}")
    print(f"  Mean bond: {np.mean(HIST_BOND_RETURNS):.4f}")
    print(f"  Mean inflation: {np.mean(HIST_INFLATION):.4f}")
    scenarios = generate_return_scenarios(N_SIMULATIONS, RETIREMENT_HORIZON)
    print(f"  Generated {scenarios['n_sims']} x {scenarios['n_years']} scenarios")
