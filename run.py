"""run.py — Run one experiment."""
import time
from prepare import generate_return_scenarios, evaluate_strategy
from strategy import strategy

scenarios = generate_return_scenarios(3000, 30)
start = time.time()
result = evaluate_strategy(strategy, scenarios)
elapsed = time.time() - start

print(f"composite_score: {result.composite_score:.6f}")
print(f"survival_rate: {result.survival_rate:.4f}")
print(f"mean_utility: {result.mean_spending_utility:.4f}")
print(f"mean_spending: {result.mean_spending_ratio:.4f}")
print(f"worst5_utility: {result.worst_5pct_utility:.4f}")
print(f"worst5_spending: {result.worst_5pct_spending:.4f}")
print(f"shortfall_years: {result.spending_shortfall_years:.1f}")
print(f"median_terminal: {result.median_terminal_wealth:.0f}")
print(f"roth_conversions: {result.mean_roth_conversions:.0f}")
print(f"spend_volatility: {result.spending_volatility:.0f}")
print(f"elapsed: {elapsed:.1f}s")
