"""
ratchet_100.py — Paper 2: 100-Experiment Autonomous Ratchet Loop
=================================================================
Tests a wide range of modifications to discover novel strategies.
"""
import subprocess, os, shutil, time, json, sys

BEST_SCORE = 0.0
LOG = []
EXP_NUM = 0

def run_exp():
    r = subprocess.run(["python", "run.py"], capture_output=True, text=True, timeout=60)
    for line in r.stdout.strip().split("\n"):
        if line.startswith("composite_score:"):
            return float(line.split(":")[1].strip())
    return 0.0

def get_metrics():
    r = subprocess.run(["python", "run.py"], capture_output=True, text=True, timeout=60)
    m = {}
    for line in r.stdout.strip().split("\n"):
        parts = line.split(":")
        if len(parts) == 2:
            try: m[parts[0].strip()] = float(parts[1].strip())
            except: pass
    return m

def write_strategy(code):
    with open("strategy.py", "w") as f:
        f.write(code)

def experiment(desc, code):
    global BEST_SCORE, EXP_NUM
    write_strategy(code)
    score = run_exp()
    if score > BEST_SCORE:
        status = "KEEP"
        delta = score - BEST_SCORE
        BEST_SCORE = score
    else:
        status = "REVERT"
        delta = score - BEST_SCORE
        # Restore best strategy
        write_strategy(BEST_CODE)
    LOG.append({"exp": EXP_NUM, "desc": desc, "score": score, "delta": delta, "status": status})
    flag = "***" if status == "KEEP" else "   "
    print(f"[{EXP_NUM:03d}] {score:.6f} ({'+' if delta>=0 else ''}{delta:.6f}) {status:6s} {flag} {desc}")
    sys.stdout.flush()
    EXP_NUM += 1
    if status == "KEEP":
        globals()['BEST_CODE'] = code
    return status == "KEEP"

# ============================================================================
# STRATEGY TEMPLATES
# ============================================================================

def make_strat(wd_rate=0.04, ss_age=67, eq=0.50, roth_conv_logic="    roth_conv = 0",
               wd_logic="", extra_init="", doc="Strategy"):
    return f'''"""strategy.py — {doc}"""
import numpy as np

def strategy(year, trad_balance, roth_balance, spending_target,
             cumulative_inflation, stock_return_last, bond_return_last,
             ss_income, rmd_amount, age, state):
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * {wd_rate}
        state['ss_claiming_age'] = {ss_age}
        state['last_wd'] = state['initial_wd']
        state['last_target'] = spending_target
{extra_init}
    target_wd = state['initial_wd'] * cumulative_inflation
{wd_logic}
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
{roth_conv_logic}
    eq_alloc = {eq}
    state['last_wd'] = target_wd
    state['last_target'] = spending_target
    return trad_wd, roth_wd, roth_conv, eq_alloc
'''

# Start
print("=" * 80)
print("PAPER 2: 100-EXPERIMENT AUTONOMOUS RATCHET LOOP")
print("=" * 80)
start_time = time.time()

# Baseline
BEST_CODE = open("strategy.py").read()
BEST_SCORE = run_exp()
LOG.append({"exp": 0, "desc": "Baseline: 4% rule, trad-first, no Roth conv, 50/50, SS@67", "score": BEST_SCORE, "delta": 0, "status": "baseline"})
print(f"[000] {BEST_SCORE:.6f} (+0.000000) baseline *** Baseline: 4% fixed, SS@67, 50/50")
EXP_NUM = 1

# ============================================================================
# WITHDRAWAL RATE SWEEP (Exp 1-8)
# ============================================================================
for rate in [0.035, 0.038, 0.042, 0.045, 0.050, 0.055, 0.032, 0.041]:
    experiment(f"withdrawal rate {rate*100:.1f}%", make_strat(wd_rate=rate))

# ============================================================================
# EQUITY ALLOCATION SWEEP (Exp 9-14)
# ============================================================================
for eq in [0.30, 0.35, 0.40, 0.45, 0.55, 0.60]:
    experiment(f"equity allocation {eq*100:.0f}%", make_strat(eq=eq))

# ============================================================================
# SOCIAL SECURITY TIMING (Exp 15-19)
# ============================================================================
for ss in [62, 64, 66, 68, 70]:
    experiment(f"SS claiming age {ss}", make_strat(ss_age=ss))

# ============================================================================
# ROTH CONVERSION STRATEGIES (Exp 20-29)
# ============================================================================
for amt in [10000, 20000, 30000, 50000]:
    experiment(f"Roth conversion ${amt:,}/yr until age 72",
        make_strat(roth_conv_logic=f"    roth_conv = {amt} if age < 72 else 0"))

for bracket in [47150, 100525]:
    experiment(f"Roth conversion to fill {bracket} bracket",
        make_strat(roth_conv_logic=f"""    taxable = trad_wd + ss_income * 0.85
    room = max(0, {bracket} - taxable)
    roth_conv = min(room, trad_balance - trad_wd)"""))

experiment("Roth convert 10% of trad balance annually",
    make_strat(roth_conv_logic="    roth_conv = min(trad_balance * 0.10, trad_balance - trad_wd)"))

experiment("Roth conversion only when market down >10%",
    make_strat(roth_conv_logic="    roth_conv = min(30000, trad_balance - trad_wd) if stock_return_last < -0.10 else 0"))

experiment("Aggressive Roth: $50K/yr until 72, $20K after",
    make_strat(roth_conv_logic="    roth_conv = min(50000 if age < 72 else 20000, trad_balance - trad_wd)"))

experiment("Roth convert to fill 22% bracket, stop at 73",
    make_strat(roth_conv_logic="""    if age < 73:
        taxable = trad_wd + ss_income * 0.85
        room = max(0, 100525 - taxable)
        roth_conv = min(room, trad_balance - trad_wd)
    else:
        roth_conv = 0"""))

# ============================================================================
# DYNAMIC WITHDRAWAL RULES (Exp 30-49)
# ============================================================================
experiment("Constant percentage: 5% of total balance",
    make_strat(wd_logic="    target_wd = (trad_balance + roth_balance) * 0.05"))

experiment("Constant percentage: 4.5% of total balance",
    make_strat(wd_logic="    target_wd = (trad_balance + roth_balance) * 0.045"))

experiment("Constant percentage: 4% of total balance",
    make_strat(wd_logic="    target_wd = (trad_balance + roth_balance) * 0.04"))

# Guardrails
for upper, lower, cut, raise_pct in [(0.06, 0.03, 0.90, 1.10), (0.07, 0.025, 0.92, 1.08),
                                      (0.055, 0.035, 0.88, 1.12), (0.065, 0.03, 0.93, 1.07)]:
    experiment(f"Guardrails: cut@{upper*100:.0f}%/{cut:.0f}x, raise@{lower*100:.1f}%/{raise_pct:.2f}x",
        make_strat(wd_logic=f"""    rate = target_wd / (trad_balance + roth_balance) if (trad_balance + roth_balance) > 0 else 1
    if rate > {upper}: target_wd *= {cut}
    if rate < {lower}: target_wd *= {raise_pct}"""))

# Vanguard dynamic
for cap_up, cap_down in [(1.05, 0.975), (1.04, 0.98), (1.06, 0.97), (1.03, 0.99)]:
    pct = 0.04
    experiment(f"Vanguard dynamic {pct*100:.0f}% cap +{(cap_up-1)*100:.0f}%/-{(1-cap_down)*100:.1f}%",
        make_strat(wd_logic=f"""    target_wd = (trad_balance + roth_balance) * {pct}
    target_wd = max(state['last_wd'] * {cap_down}, min(target_wd, state['last_wd'] * {cap_up}))"""))

# Capped inflation (from Paper 1 discovery)
for cap in [0.03, 0.035, 0.04, 0.045]:
    experiment(f"Capped inflation adjustment (max {cap*100:.1f}%/yr)",
        make_strat(wd_logic=f"""    if year > 0:
        yr_infl = (spending_target / state['last_target']) - 1.0
        capped = max(0, min(yr_infl, {cap}))
        target_wd = state['last_wd'] * (1 + capped)"""))

# Actuarial / TPAW
experiment("Actuarial: 1/(remaining years) with 90% safety",
    make_strat(wd_logic="""    remaining = max(1, 30 - year)
    target_wd = (trad_balance + roth_balance) * 0.90 / remaining"""))

experiment("Endowment: 4.5% of 3yr trailing avg",
    make_strat(extra_init="        state['hist'] = [trad_balance + roth_balance]",
               wd_logic="""    state['hist'].append(trad_balance + roth_balance)
    lookback = state['hist'][-3:]
    target_wd = sum(lookback) / len(lookback) * 0.045"""))

# ============================================================================
# COMBINED STRATEGIES (Exp 50-79)
# ============================================================================

# Best withdrawal + best SS + best equity + Roth conversion
for wd in [0.038, 0.040, 0.042, 0.045]:
    for ss in [67, 70]:
        for roth in [0, 20000, 50000]:
            r_logic = f"    roth_conv = min({roth}, trad_balance - trad_wd) if age < 72 else 0" if roth > 0 else "    roth_conv = 0"
            experiment(f"Combined: wd={wd*100:.1f}% SS@{ss} Roth=${roth/1000:.0f}K/yr",
                make_strat(wd_rate=wd, ss_age=ss, roth_conv_logic=r_logic))

# Capped inflation + delayed SS + Roth
for cap in [0.035, 0.04]:
    for roth in [0, 20000, 30000]:
        r_logic = f"    roth_conv = min({roth}, trad_balance - trad_wd) if age < 72 else 0" if roth > 0 else "    roth_conv = 0"
        experiment(f"CappedInfl@{cap*100:.1f}% + SS@70 + Roth${roth/1000:.0f}K",
            make_strat(wd_rate=0.042, ss_age=70, roth_conv_logic=r_logic,
                       wd_logic=f"""    if year > 0:
        yr_infl = (spending_target / state['last_target']) - 1.0
        capped = max(0, min(yr_infl, {cap}))
        target_wd = state['last_wd'] * (1 + capped)"""))

# Guardrails + Roth + delayed SS
for roth in [0, 20000, 50000]:
    r_logic = f"    roth_conv = min({roth}, trad_balance - trad_wd) if age < 72 else 0" if roth > 0 else "    roth_conv = 0"
    experiment(f"Guardrails + SS@70 + Roth${roth/1000:.0f}K",
        make_strat(ss_age=70, roth_conv_logic=r_logic,
                   wd_logic="""    rate = target_wd / (trad_balance + roth_balance) if (trad_balance + roth_balance) > 0 else 1
    if rate > 0.06: target_wd *= 0.90
    if rate < 0.03: target_wd *= 1.10"""))

# ============================================================================
# ADVANCED COMBINATIONS (Exp 80-99)
# ============================================================================

# Funded ratio adaptive + Roth
for roth in [0, 30000]:
    r_logic = f"    roth_conv = min({roth}, trad_balance - trad_wd) if age < 72 else 0" if roth > 0 else "    roth_conv = 0"
    experiment(f"Funded-ratio adaptive + Roth${roth/1000:.0f}K",
        make_strat(ss_age=70, roth_conv_logic=r_logic,
                   wd_logic="""    total = trad_balance + roth_balance
    remaining = max(1, 30 - year)
    funded = total / (spending_target * remaining * 0.85) if spending_target > 0 else 1.0
    if funded > 1.5: rate = 0.055
    elif funded > 1.2: rate = 0.048
    elif funded > 1.0: rate = 0.042
    elif funded > 0.8: rate = 0.035
    else: rate = 0.028
    target_wd = total * rate
    ceiling = state['last_wd'] * 1.07
    floor = state['last_wd'] * 0.93
    target_wd = max(floor, min(target_wd, ceiling))"""))

# Rising equity with dynamic spending
for start_eq, end_eq in [(0.30, 0.60), (0.25, 0.55), (0.35, 0.65)]:
    step = (end_eq - start_eq) / 30
    experiment(f"Rising equity {start_eq*100:.0f}->{end_eq*100:.0f}% + Vanguard dynamic",
        make_strat(ss_age=70, eq=f"min({end_eq}, {start_eq} + year * {step:.4f})",
                   wd_logic=f"""    target_wd = (trad_balance + roth_balance) * 0.042
    target_wd = max(state['last_wd'] * 0.975, min(target_wd, state['last_wd'] * 1.05))"""))

# Bracket-aware Roth + capped inflation + delayed SS
experiment("Bracket Roth + CappedInfl@3.5% + SS@70 + 40% eq",
    make_strat(wd_rate=0.042, ss_age=70, eq=0.40,
               roth_conv_logic="""    if age < 73:
        taxable = trad_wd + ss_income * 0.85
        room = max(0, 100525 - taxable)
        roth_conv = min(room, trad_balance - trad_wd)
    else:
        roth_conv = 0""",
               wd_logic="""    if year > 0:
        yr_infl = (spending_target / state['last_target']) - 1.0
        capped = max(0, min(yr_infl, 0.035))
        target_wd = state['last_wd'] * (1 + capped)"""))

# Same with different equity
experiment("Bracket Roth + CappedInfl@3.5% + SS@70 + 50% eq",
    make_strat(wd_rate=0.042, ss_age=70, eq=0.50,
               roth_conv_logic="""    if age < 73:
        taxable = trad_wd + ss_income * 0.85
        room = max(0, 100525 - taxable)
        roth_conv = min(room, trad_balance - trad_wd)
    else:
        roth_conv = 0""",
               wd_logic="""    if year > 0:
        yr_infl = (spending_target / state['last_target']) - 1.0
        capped = max(0, min(yr_infl, 0.035))
        target_wd = state['last_wd'] * (1 + capped)"""))

# Full bracket fill + funded ratio
experiment("Bracket Roth + Funded-ratio + SS@70",
    make_strat(ss_age=70, eq=0.45,
               roth_conv_logic="""    if age < 73:
        taxable = trad_wd + ss_income * 0.85
        room = max(0, 100525 - taxable)
        roth_conv = min(room, trad_balance - trad_wd)
    else:
        roth_conv = 0""",
               wd_logic="""    total = trad_balance + roth_balance
    remaining = max(1, 30 - year)
    funded = total / (spending_target * remaining * 0.85) if spending_target > 0 else 1.0
    if funded > 1.5: rate = 0.052
    elif funded > 1.2: rate = 0.046
    elif funded > 1.0: rate = 0.040
    else: rate = 0.033
    target_wd = total * rate
    ceiling = state['last_wd'] * 1.06
    floor = state['last_wd'] * 0.94
    target_wd = max(floor, min(target_wd, ceiling))"""))

# Roth-first in low-income years
experiment("Roth-first withdrawals when income < $50K + SS@70",
    make_strat(ss_age=70, wd_logic="""    net_need = max(0, target_wd - ss_income)
    if ss_income < 50000 and roth_balance > 0:
        roth_wd_temp = min(net_need * 0.6, roth_balance)
        trad_wd_temp = max(rmd_amount, net_need - roth_wd_temp)
    else:
        trad_wd_temp = min(max(net_need, rmd_amount), trad_balance)
        roth_wd_temp = max(0, min(net_need - trad_wd_temp, roth_balance))
    # Override the default withdrawal logic below
    state['_override_trad'] = trad_wd_temp
    state['_override_roth'] = roth_wd_temp"""))

# Aggressive: high withdrawal + high Roth + delayed SS
experiment("Aggressive: 5% wd + $50K Roth + SS@70 + 55% eq",
    make_strat(wd_rate=0.05, ss_age=70, eq=0.55,
               roth_conv_logic="    roth_conv = min(50000, trad_balance - trad_wd) if age < 72 else 0"))

# Conservative: low withdrawal + no Roth + early SS
experiment("Conservative: 3.2% wd + no Roth + SS@62 + 35% eq",
    make_strat(wd_rate=0.032, ss_age=62, eq=0.35))

# Bucket strategy approximation
experiment("Bucket: 2yr cash reserve + dynamic equity",
    make_strat(ss_age=70, eq="max(0.30, 0.55 - max(0, (0.04 - stock_return_last)) * 2)",
               wd_logic="""    total = trad_balance + roth_balance
    if year < 2:
        target_wd = spending_target  # spend from 'cash bucket'
    else:
        target_wd = state['initial_wd'] * cumulative_inflation"""))

# Fill remaining to get to ~100
remaining = 100 - EXP_NUM
if remaining > 0:
    # Fine-tune the current best with micro-adjustments
    for wd_adj in [0.001, -0.001, 0.002, -0.002, 0.003]:
        if EXP_NUM >= 100: break
        base_wd = 0.04 + wd_adj
        experiment(f"Fine-tune: wd={base_wd*100:.1f}% + current best features",
            make_strat(wd_rate=base_wd, ss_age=70, eq=0.40,
                       roth_conv_logic="""    if age < 73:
        taxable = trad_wd + ss_income * 0.85
        room = max(0, 100525 - taxable)
        roth_conv = min(room, trad_balance - trad_wd)
    else:
        roth_conv = 0""",
                       wd_logic="""    if year > 0:
        yr_infl = (spending_target / state['last_target']) - 1.0
        capped = max(0, min(yr_infl, 0.035))
        target_wd = state['last_wd'] * (1 + capped)"""))

# ============================================================================
# SUMMARY
# ============================================================================
elapsed = time.time() - start_time
keeps = sum(1 for e in LOG if e['status'] == 'KEEP')
reverts = sum(1 for e in LOG if e['status'] == 'REVERT')

print("\n" + "=" * 80)
print(f"COMPLETE: {len(LOG)} experiments in {elapsed:.0f} seconds")
print(f"Kept: {keeps}, Reverted: {reverts}")
print(f"Starting score: {LOG[0]['score']:.6f}")
print(f"Final score: {BEST_SCORE:.6f}")
print(f"Improvement: {((BEST_SCORE / LOG[0]['score']) - 1) * 100:.2f}%")
print("=" * 80)

# Top 10
print(f"\n{'Rank':>4} {'Exp':>4} {'Score':>10} {'Description'}")
print("-" * 80)
sorted_log = sorted(LOG, key=lambda x: x['score'], reverse=True)
for rank, e in enumerate(sorted_log[:10], 1):
    print(f"{rank:4d} {e['exp']:4d} {e['score']:10.6f}  {e['desc']}")

# Retained improvements
print(f"\nRETAINED IMPROVEMENTS (in order):")
print(f"{'Exp':>4} {'Score':>10} {'Delta':>10} {'Description'}")
print("-" * 80)
for e in LOG:
    if e['status'] in ('KEEP', 'baseline'):
        print(f"{e['exp']:4d} {e['score']:10.6f} {e['delta']:+10.6f}  {e['desc']}")

# Save
with open("experiment_log.json", "w") as f:
    json.dump({"experiments": LOG, "final_score": BEST_SCORE, "elapsed": elapsed,
               "keeps": keeps, "reverts": reverts}, f, indent=2)

with open("experiment_log.tsv", "w") as f:
    f.write("exp\tscore\tdelta\tstatus\tdescription\n")
    for e in LOG:
        f.write(f"{e['exp']}\t{e['score']:.6f}\t{e['delta']:+.6f}\t{e['status']}\t{e['desc']}\n")

# Final metrics
print("\nFINAL STRATEGY METRICS:")
write_strategy(BEST_CODE)
os.system("python run.py")

# Save best strategy
with open("best_strategy.py", "w") as f:
    f.write(BEST_CODE)
print(f"\nBest strategy saved to best_strategy.py")
