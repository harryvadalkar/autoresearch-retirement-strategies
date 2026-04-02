# Can AI Agents Discover Novel Retirement Withdrawal Strategies?

### An Autonomous Experimental Approach Using Historical Market Data

**Paper Status**: Targeting JFCP Special Issue — "AI and Digital Technology in Consumer Finance"

---

## Key Results

**97 experiments, 294 seconds, 1.76% improvement over the 4% rule.**

Agent-discovered strategy:
```
4.5% initial withdrawal rate
Social Security delayed to age 70
$20,000/year Roth conversions until age 72
50/50 stock/bond allocation
```

## Structure

```
code/       — 8 Python scripts (simulation engine, ratchet loop, stress tests, figures, audit)
data/       — Experiment logs and stress test results (TSV + JSON)
figures/    — 4 publication figures (300 DPI PNG)
supplementary/ — Agent-discovered strategy file
```

## Quick Start

```bash
cd code
python run.py                # Single experiment (~2.5s)
python ratchet_100.py        # Full 97-experiment loop (~5 min)
python stress_tests.py       # 3-environment stress tests
python generate_figures.py   # Generate figures
python paper2_audit.py       # Verification suite
```
