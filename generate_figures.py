"""generate_figures.py — Paper 2 publication figures."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

plt.rcParams.update({
    'font.family': 'serif', 'font.size': 10, 'axes.titlesize': 11,
    'axes.labelsize': 10, 'xtick.labelsize': 9, 'ytick.labelsize': 9,
    'legend.fontsize': 8, 'figure.dpi': 300, 'savefig.dpi': 300,
    'savefig.bbox': 'tight', 'axes.spines.top': False, 'axes.spines.right': False,
})

NAVY = '#1B3A5C'; TEAL = '#0F6E56'; CORAL = '#D85A30'; GOLD = '#BA7517'
GRAY = '#5F5E5A'; LIGHT = '#B4B2A9'; PURPLE = '#534AB7'

with open('experiment_log.json') as f:
    exp_log = json.load(f)
with open('stress_results.json') as f:
    stress = json.load(f)

# =====================================================================
# FIGURE 1: Ratchet Loop Score Trajectory
# =====================================================================
fig, ax = plt.subplots(figsize=(8, 4))

exps = exp_log['experiments']
x = [e['exp'] for e in exps]
scores = [e['score'] for e in exps]
statuses = [e['status'] for e in exps]

# Best score trajectory
best = [exps[0]['score']]
for e in exps[1:]:
    best.append(max(best[-1], e['score']))

ax.scatter([e['exp'] for e in exps if e['status'] == 'REVERT'],
           [e['score'] for e in exps if e['status'] == 'REVERT'],
           c=LIGHT, s=15, alpha=0.5, label='Reverted', zorder=3)
ax.scatter([e['exp'] for e in exps if e['status'] == 'KEEP'],
           [e['score'] for e in exps if e['status'] == 'KEEP'],
           c=TEAL, s=40, marker='D', label='Retained', zorder=4)
ax.scatter([exps[0]['exp']], [exps[0]['score']],
           c=NAVY, s=60, marker='s', label='Baseline', zorder=5)
ax.plot(x, best, color=CORAL, linewidth=1.5, linestyle='--', alpha=0.7, label='Best score trajectory')

ax.set_xlabel('Experiment number')
ax.set_ylabel('Composite score')
ax.set_title('Figure 1. Autonomous ratchet loop: 97 experiments, 6 retained improvements')
ax.legend(loc='lower right', frameon=False)
ax.set_ylim(0.80, 1.00)

plt.tight_layout()
plt.savefig('figure1_ratchet_trajectory.png', dpi=300)
plt.close()
print("Figure 1 saved.")

# =====================================================================
# FIGURE 2: Cross-Environment Comparison
# =====================================================================
fig, ax = plt.subplots(figsize=(8, 5))

comp = stress['comparison']
labels = [c['strategy'][:30] for c in comp]
base = [c['base'] for c in comp]
low = [c['low_return'] for c in comp]
seq = [c['seq_risk'] for c in comp]

x = np.arange(len(labels))
width = 0.25

ax.bar(x - width, base, width, label='Base (1928-2024)', color=NAVY, alpha=0.85)
ax.bar(x, low, width, label='Low-return (2000-2024)', color=CORAL, alpha=0.85)
ax.bar(x + width, seq, width, label='Sequence risk', color=TEAL, alpha=0.85)

ax.set_ylabel('Composite score')
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=7)
ax.set_ylim(0.94, 1.00)
ax.legend(loc='lower left', frameon=False)
ax.set_title('Figure 2. Strategy robustness across three market environments')

plt.tight_layout()
plt.savefig('figure2_environment_comparison.png', dpi=300)
plt.close()
print("Figure 2 saved.")

# =====================================================================
# FIGURE 3: Roth Conversion Impact
# =====================================================================
fig, ax = plt.subplots(figsize=(6, 4.5))

roth_exps = [(e['desc'], e['score']) for e in exps
             if 'Roth' in e['desc'] or 'roth' in e['desc'].lower()
             or e['exp'] == 0]
# Add baseline
roth_data = [
    ("No Roth (baseline)", exps[0]['score']),
    ("$10K/yr Roth", next(e['score'] for e in exps if e['exp'] == 20)),
    ("$20K/yr Roth", next(e['score'] for e in exps if e['exp'] == 21)),
    ("$30K/yr Roth", next(e['score'] for e in exps if e['exp'] == 22)),
    ("$50K/yr Roth", next(e['score'] for e in exps if e['exp'] == 23)),
    ("10% of trad/yr", next(e['score'] for e in exps if e['exp'] == 26)),
    ("Fill 12% bracket", next(e['score'] for e in exps if e['exp'] == 24)),
    ("Fill 22% bracket", next(e['score'] for e in exps if e['exp'] == 25)),
    ("Agent best\n(4.5%+SS70+$20K)", exp_log['final_score']),
]

labels_r = [d[0] for d in roth_data]
scores_r = [d[1] for d in roth_data]
colors = [NAVY] + [CORAL]*7 + [TEAL]

bars = ax.barh(range(len(labels_r)), scores_r, color=colors, alpha=0.85, height=0.6)
ax.axvline(x=exps[0]['score'], color=LIGHT, linewidth=0.8, linestyle=':', label='Baseline score')
ax.set_yticks(range(len(labels_r)))
ax.set_yticklabels(labels_r, fontsize=8)
ax.set_xlabel('Composite score')
ax.set_title('Figure 3. Impact of Roth conversion strategies on composite score')
ax.set_xlim(0.80, 1.00)
ax.invert_yaxis()

plt.tight_layout()
plt.savefig('figure3_roth_impact.png', dpi=300)
plt.close()
print("Figure 3 saved.")

# =====================================================================
# FIGURE 4: Strategy Component Breakdown
# =====================================================================
fig, axes = plt.subplots(1, 3, figsize=(10, 4))

# Get base case results for top strategies
base_results = [r for r in stress['all_results'] if 'Base' in r['environment']]

strat_names_short = ['4% rule', 'Agent best', '5% fixed', '4.5%+SS70', '4.5%+Roth', 'Const 5%', 'Guardrails']

# Survival
ax = axes[0]
surv = [r['survival'] for r in base_results]
ax.barh(range(len(strat_names_short)), surv, color=NAVY, alpha=0.8, height=0.6)
ax.set_yticks(range(len(strat_names_short)))
ax.set_yticklabels(strat_names_short, fontsize=8)
ax.set_xlabel('Survival rate')
ax.set_title('Portfolio survival', fontsize=10)
ax.set_xlim(0.97, 1.005)
ax.invert_yaxis()

# Spending utility
ax = axes[1]
util = [r['utility'] for r in base_results]
ax.barh(range(len(strat_names_short)), util, color=TEAL, alpha=0.8, height=0.6)
ax.set_yticks(range(len(strat_names_short)))
ax.set_yticklabels([], fontsize=8)
ax.set_xlabel('Mean spending utility')
ax.set_title('Spending utility', fontsize=10)
ax.set_xlim(0.95, 1.05)
ax.invert_yaxis()

# Worst 5%
ax = axes[2]
w5 = [r['worst5_spend'] for r in base_results]
ax.barh(range(len(strat_names_short)), w5, color=CORAL, alpha=0.8, height=0.6)
ax.set_yticks(range(len(strat_names_short)))
ax.set_yticklabels([], fontsize=8)
ax.set_xlabel('Worst 5th pctl spending')
ax.set_title('Downside protection', fontsize=10)
ax.set_xlim(0.85, 1.02)
ax.invert_yaxis()

fig.suptitle('Figure 4. Strategy performance decomposition (base case)', fontsize=11, y=1.02)
plt.tight_layout()
plt.savefig('figure4_decomposition.png', dpi=300)
plt.close()
print("Figure 4 saved.")

print("\nAll figures generated.")
