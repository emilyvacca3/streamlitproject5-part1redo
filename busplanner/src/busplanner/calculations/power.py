"""Power and energy related functions
"""
import pandas as pd
from busplanner.calculations import defaults as kwh

def safety_margin() -> float:
    return kwh.MAX_SOC*max(kwh.SOH)*kwh.SAFETY_MARGIN

def max_charge() -> float:
    return kwh.MAX_SOC*min(kwh.SOH)

def energy_levels(bus_plan: pd.DataFrame):
    bus_plan = bus_plan.copy()

    bus_plan['cum_consumption'] = bus_plan.groupby('bus')['energy consumption'].cumsum()
    bus_plan['energy_level'] = max_charge() - bus_plan['cum_consumption']

    return bus_plan

def powerpertrip(distance_series: pd.Series, how='avr'):
    """Calculates how much power it takes to go from one location to another
    """
    if kwh.ABSOLUTE_CON:
        d = distance_series.copy()
    else:
        d = 1000
    
    match how:
        case 'avr':
            avr = 0.5 * min(kwh.CON_PER_M) + 0.5 * max(kwh.CON_PER_M)
            return d * avr
        case 'min':
            return d * min(kwh.CON_PER_M)
        case 'max':
            return d * max(kwh.CON_PER_M)
        case _:
            return d


print('calculations: power.py OK')