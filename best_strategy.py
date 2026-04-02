"""strategy.py — Agent-discovered best: 4.5% + SS@70 + $20K Roth"""
import numpy as np

def strategy(year, trad_balance, roth_balance, spending_target,
             cumulative_inflation, stock_return_last, bond_return_last,
             ss_income, rmd_amount, age, state):
    if year == 0:
        state['initial_wd'] = (trad_balance + roth_balance) * 0.045
        state['ss_claiming_age'] = 70
        state['last_wd'] = state['initial_wd']
        state['last_target'] = spending_target
    target_wd = state['initial_wd'] * cumulative_inflation
    net_need = max(0, target_wd - ss_income)
    trad_wd = min(max(net_need, rmd_amount), trad_balance)
    roth_wd = max(0, min(net_need - trad_wd, roth_balance))
    roth_conv = min(20000, trad_balance - trad_wd) if age < 72 else 0
    eq_alloc = 0.5
    state['last_wd'] = target_wd
    state['last_target'] = spending_target
    return trad_wd, roth_wd, roth_conv, eq_alloc
