"""
stress_tests.py — Paper 2: Cross-Environment Robustness Testing
=================================================================
Tests the top strategies from the 97-experiment ratchet loop under:
1. Base case (historical bootstrap 1928-2024)
2. Low-return bootstrap (post-2000 only: 2000-2024)
3. Sequence-of-returns risk (forced -30%, -15%, -5% in years 1-3)
"""

import numpy as np
import json
import time
from prepare import (HIST_STOCK_RETURNS, HIST_BOND_RETURNS, HIST_INFLATION,
                     evaluate_strategy, N_SIMULATIONS, RETIREMENT_HORIZON,
                     RANDOM_SEED, calculate_ss_annual)

# ============================================================================
# SCENARIO GENERATORS
# ============================================================================

def generate_base_scenarios(n_sims=2000, n_years=30, seed=RANDOM_SEED):
    """Bootstrap from full history 1928-2024."""
    rng = np.random.default_rng(seed)
    n_hist = len(HIST_STOCK_RETURNS)
    indices = rng.integers(0, n_hist, size=(n_sims, n_years))
    return {
        'stock_returns': HIST_STOCK_RETURNS[indices],
        'bond_returns': HIST_BOND_RETURNS[indices],
        'inflation': HIST_INFLATION[indices],
        'n_sims': n_sims, 'n_years': n_years,
    }

def generate_low_return_scenarios(n_sims=2000, n_years=30, seed=RANDOM_SEED):
    """Bootstrap ONLY from 2000-2024 (lower return era).
    Includes dot-com crash, GFC, COVID crash, 2022 bear market."""
    rng = np.random.default_rng(seed)
    # 2000 = index 72 in our 1928-2024 array (year 2000 is the 73rd entry)
    start_idx = 72
    n_recent = len(HIST_STOCK_RETURNS) - start_idx  # 25 years
    recent_stocks = HIST_STOCK_RETURNS[start_idx:]
    recent_bonds = HIST_BOND_RETURNS[start_idx:]
    recent_inflation = HIST_INFLATION[start_idx:]
    
    indices = rng.integers(0, n_recent, size=(n_sims, n_years))
    return {
        'stock_returns': recent_stocks[indices],
        'bond_returns': recent_bonds[indices],
        'inflation': recent_inflation[indices],
        'n_sims': n_sims, 'n_years': n_years,
    }

def generate_sequence_risk_scenarios(n_sims=2000, n_years=30, seed=RANDOM_SEED):
    """Base bootstrap but force GFC-like crash in years 1-3."""
    rng = np.random.default_rng(seed)
    n_hist = len(HIST_STOCK_RETURNS)
    indices = rng.integers(0, n_hist, size=(n_sims, n_years))
    
    scenarios = {
        'stock_returns': HIST_STOCK_RETURNS[indices].copy(),
        'bond_returns': HIST_BOND_RETURNS[indices].copy(),
        'inflation': HIST_INFLATION[indices].copy(),
        'n_sims': n_sims, 'n_years': n_years,
    }
    # Force poor early stock returns (GFC-like)
    scenarios['stock_returns'][:, 0] = rng.normal(-0.30, 0.05, n_sims)
    scenarios['stock_returns'][:, 1] = rng.normal(-0.15, 0.08, n_sims)
    scenarios['stock_returns'][:, 2] = rng.normal(-0.05, 0.10, n_sims)
    # Bonds do well in crisis
    scenarios['bond_returns'][:, 0] = rng.normal(0.10, 0.03, n_sims)
    scenarios['bond_returns'][:, 1] = rng.normal(0.06, 0.03, n_sims)
    return scenarios


# ============================================================================
# STRATEGY IMPLEMENTATIONS (top strategies from ratchet loop)
# ============================================================================

def strat_baseline_4pct(year, trad_balance, roth_balance, spending_target,
                        cumulative_inflation, stock_return_last, bond_return_last,
                        ss_income, rmd_amount, age, state):
    """Baseline: 4% rule, SS@67, no Roth, 50/50."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.04
        state['ss_claiming_age'] = 67
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    return trad_wd, roth_wd, 0, 0.50

def strat_agent_best(year, trad_balance, roth_balance, spending_target,
                     cumulative_inflation, stock_return_last, bond_return_last,
                     ss_income, rmd_amount, age, state):
    """Agent-discovered: 4.5%, SS@70, $20K Roth/yr, 50/50."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.045
        state['ss_claiming_age'] = 70
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    roth_conv = min(20000, trad_balance - trad_wd) if age < 72 else 0
    return trad_wd, roth_wd, roth_conv, 0.50

def strat_5pct(year, trad_balance, roth_balance, spending_target,
               cumulative_inflation, stock_return_last, bond_return_last,
               ss_income, rmd_amount, age, state):
    """5% fixed, SS@67, no Roth, 50/50."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.05
        state['ss_claiming_age'] = 67
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    return trad_wd, roth_wd, 0, 0.50

def strat_45_ss70_noroth(year, trad_balance, roth_balance, spending_target,
                         cumulative_inflation, stock_return_last, bond_return_last,
                         ss_income, rmd_amount, age, state):
    """4.5% fixed, SS@70, no Roth, 50/50."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.045
        state['ss_claiming_age'] = 70
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    return trad_wd, roth_wd, 0, 0.50

def strat_45_ss67_roth20(year, trad_balance, roth_balance, spending_target,
                         cumulative_inflation, stock_return_last, bond_return_last,
                         ss_income, rmd_amount, age, state):
    """4.5% fixed, SS@67, $20K Roth, 50/50."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.045
        state['ss_claiming_age'] = 67
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    roth_conv = min(20000, trad_balance - trad_wd) if age < 72 else 0
    return trad_wd, roth_wd, roth_conv, 0.50

def strat_const_pct_5(year, trad_balance, roth_balance, spending_target,
                      cumulative_inflation, stock_return_last, bond_return_last,
                      ss_income, rmd_amount, age, state):
    """Constant 5% of current portfolio."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.05
        state['ss_claiming_age'] = 67
        state['last_wd'] = state['initial_wd']
        state['last_target'] = spending_target
    target_wd = (trad_balance + roth_balance) * 0.05
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    state['last_wd'] = target_wd
    state['last_target'] = spending_target
    return trad_wd, roth_wd, 0, 0.50

def strat_guardrails(year, trad_balance, roth_balance, spending_target,
                     cumulative_inflation, stock_return_last, bond_return_last,
                     ss_income, rmd_amount, age, state):
    """Guyton-Klinger guardrails, 5% initial, SS@67."""
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.05
        state['ss_claiming_age'] = 67
        state['last_wd'] = state['initial_wd']
        state['last_target'] = spending_target
    target_wd = state['initial_wd'] * cumulative_inflation
    total = trad_balance + roth_balance
    rate = target_wd / total if total > 0 else 1
    if rate > 0.06: target_wd *= 0.90
    if rate < 0.03: target_wd *= 1.10
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    state['last_wd'] = target_wd
    state['last_target'] = spending_target
    return trad_wd, roth_wd, 0, 0.50


STRATEGIES = [
    ("Baseline 4% rule", strat_baseline_4pct),
    ("Agent best: 4.5% + SS@70 + $20K Roth", strat_agent_best),
    ("5% fixed rate", strat_5pct),
    ("4.5% + SS@70, no Roth", strat_45_ss70_noroth),
    ("4.5% + SS@67 + $20K Roth", strat_45_ss67_roth20),
    ("Constant 5% of portfolio", strat_const_pct_5),
    ("Guyton-Klinger guardrails", strat_guardrails),
]


# ============================================================================
# RUN ALL STRESS TESTS
# ============================================================================

def run_all():
    print("Generating scenarios...")
    base = generate_base_scenarios()
    low_ret = generate_low_return_scenarios()
    seq_risk = generate_sequence_risk_scenarios()
    
    print(f"  Base: mean stock={np.mean(base['stock_returns']):.4f} bond={np.mean(base['bond_returns']):.4f}")
    print(f"  Low-return: mean stock={np.mean(low_ret['stock_returns']):.4f} bond={np.mean(low_ret['bond_returns']):.4f}")
    print(f"  Seq-risk: yr1 stock mean={np.mean(seq_risk['stock_returns'][:,0]):.4f}")
    
    envs = [("Base (1928-2024)", base), ("Low-Return (2000-2024)", low_ret), ("Sequence Risk", seq_risk)]
    
    all_results = []
    
    for env_name, scenarios in envs:
        print(f"\n{'='*70}")
        print(f"ENVIRONMENT: {env_name}")
        print(f"{'='*70}")
        
        for strat_name, strat_fn in STRATEGIES:
            start = time.time()
            result = evaluate_strategy(strat_fn, scenarios)
            elapsed = time.time() - start
            
            row = {
                'environment': env_name,
                'strategy': strat_name,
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
            }
            all_results.append(row)
            
            print(f"  {strat_name:<38s} Score={result.composite_score:.4f} "
                  f"Surv={result.survival_rate:.3f} Util={result.mean_spending_utility:.3f} "
                  f"Spend={result.mean_spending_ratio:.3f} W5={result.worst_5pct_spending:.3f}")
    
    # Summary comparison
    print(f"\n{'='*70}")
    print("CROSS-ENVIRONMENT COMPARISON")
    print(f"{'='*70}")
    print(f"\n{'Strategy':<38s} {'Base':>7} {'LowRet':>7} {'SeqRsk':>7} {'Min':>7} {'Drop%':>7}")
    print("-" * 75)
    
    comparison = []
    for strat_name, _ in STRATEGIES:
        base_r = next(r for r in all_results if r['strategy'] == strat_name and 'Base' in r['environment'])
        low_r = next(r for r in all_results if r['strategy'] == strat_name and 'Low' in r['environment'])
        seq_r = next(r for r in all_results if r['strategy'] == strat_name and 'Seq' in r['environment'])
        mn = min(base_r['composite'], low_r['composite'], seq_r['composite'])
        drop = ((base_r['composite'] - low_r['composite']) / base_r['composite']) * 100
        
        print(f"  {strat_name:<36s} {base_r['composite']:7.4f} {low_r['composite']:7.4f} "
              f"{seq_r['composite']:7.4f} {mn:7.4f} {drop:6.1f}%")
        
        comparison.append({
            'strategy': strat_name,
            'base': base_r['composite'], 'base_survival': base_r['survival'],
            'low_return': low_r['composite'], 'low_survival': low_r['survival'],
            'seq_risk': seq_r['composite'], 'seq_survival': seq_r['survival'],
            'min_score': mn, 'drop_pct': drop,
            'base_spending': base_r['spending'], 'low_spending': low_r['spending'],
            'base_roth': base_r['roth_conv'],
        })
    
    # Save
    with open("stress_results.json", "w") as f:
        json.dump({"all_results": all_results, "comparison": comparison}, f, indent=2)
    
    with open("stress_comparison.tsv", "w") as f:
        f.write("strategy\tbase\tlow_return\tseq_risk\tmin\tdrop_pct\n")
        for c in comparison:
            f.write(f"{c['strategy']}\t{c['base']:.6f}\t{c['low_return']:.6f}\t"
                    f"{c['seq_risk']:.6f}\t{c['min_score']:.6f}\t{c['drop_pct']:.1f}\n")
    
    print("\nSaved: stress_results.json, stress_comparison.tsv")

if __name__ == "__main__":
    run_all()
