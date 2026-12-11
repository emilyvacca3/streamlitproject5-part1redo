"""Default and configurable values.
"""

import re
import pandas as pd

"""Power variables
"""
# SOH is the estimated state of health of the buses deployed. 
#   If the SOH is None, there is no estimation, every bus has a predetermined/precalculated SOH 
SOH: tuple[float, float] | None = (0.85, 0.95)

# Safety Margin is the minimum SOC that a bus must keep before charging.
SAFETY_MARGIN: float = 0.1 #10%

# Maximum battery capacity of a bus, ignoring the buses' State of Healths.
# SOC is the current energy level, or State of Charge, in kWh.
MAX_SOC: int = 300 #kWh
# The % of starting State of Charge, taken from the max soc or equal to the SOH, if MAX_SOC * SOC > SOH. 
SOC: float = 0.9
# If False (default), the starting SOC is calculated using the SOH instead of MAX_SOC.
ABSOLUTE_SOC: bool = False 

# Idle consumption is the amount of kWh per minute a bus consumes while it is idling.
IDLE: float = 1/12 #kW

# How fast do chargers charge (per minute)?
# A bus charges at the fast charge rate while its SOC is lower than the threshold.
FAST_CHARGE: float = 7.5 #kW
SLOW_THRESHOLD: float = 0.9 #90% of the bus's SOH
# ABSOLUTE_THRESHOLD = SOH * SLOW_THRESHOLD
SLOW_CHARGE: float = 1.0 #kW

#The estimated average consumption for a bus to move 1m.
#   The estimated con per m is equal to the average of the given range
CON_PER_M: tuple[float, float] = (0.0007, 0.0025) #kW, average 0.0016 #kW
#   Specify if the energy column is taken as is or  per minute (idle, charging) and m (trips)
ABSOLUTE_CON: bool = True
"""Import variables
"""
#At what time (in minutes) does the schedule consider it a new day.
MIDNIGHT: int = 180

"""Checker variables
"""
#A list with each charging spot.
# Common uploaded variants such as 'Garage' or 'EHV GARAGE' should map to the same canonical name.
CHARGER: list[str] = ['ehvgar']

#A set of the required columns
REQ_COL: set[str] = set(
    [
        'start location', 
        'end location', 
        'start time', 
        'end time', 
        'activity', 
        'line', 
        'bus',
        'energy consumption'
    ]
)


ACTIVITIES: set[str] = set(['service trip', 'material trip', 'charging', 'idle'])

print('calculations: defaults.py OK')