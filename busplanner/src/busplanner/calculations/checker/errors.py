"""File mistakes that cannot be fixed by the tool
"""
import pandas as pd
import numpy as np
from busplanner.calculations.defaults import CHARGER, ACTIVITIES, REQ_COL, normalize_location_name
from busplanner.calculations.power import energy_levels, safety_margin
from busplanner.calculations.imports import find_bustrip

def gaps(bus_plan: pd.DataFrame) -> pd.DataFrame | bool:
    '''
    Checks for gaps in the bus plan where a bus has a gap/overlap between its end time and the next start time.

    Parameters:
    ---------
    bus_plan : pd.DataFrame
        A pandas DataFrame containing the bus plan with columns for at least 'start time', 'end time', and 'bus'.

    Returns:
    ---------
    gap_data : list
        A list of dictionaries containing information about gaps or overlaps for each bus, including the bus identifier, gap time, previous end time, and current start time.
    '''
    bus_plan = bus_plan.copy().sort_values(by='bus')
    bus_plan['end time'] = bus_plan.groupby('bus')['end time'].shift(1)
    bus_plan['end time'] = bus_plan['end time'].fillna(
        bus_plan['start time'].iloc[0])
    bus_plan['gap'] = bus_plan['start time'] - bus_plan['end time']
    bus_plan = bus_plan[bus_plan['gap'] != 0]
    return True if len(bus_plan) == 0 else bus_plan

def bus_teleport(bus_plan: pd.DataFrame) -> pd.DataFrame | bool: 
    '''
    Checks if the start location of a buses next trip matches the end location of its previous trip.

    Parameters:
    ---------
    bus_plan : pd.DataFrame
        A pandas DataFrame containing the bus plan with columns for at least 'start location', 'end location', and 'bus'.

    Returns:
    ---------
    location_mismatches : list
        A list of dictionaries containing information about mismatches in start and end locations for each bus, including the bus identifier, previous end location, and current start location.
        also includes the start and end times to find the specific trip that has the issue.
    '''
    bus_plan = bus_plan.copy().sort_values(by='bus')
    bus_plan['end location'] = bus_plan.groupby('bus')['end location'].shift(1)
    bus_plan['end location'] = bus_plan['end location'].fillna(
        bus_plan['start location'].iloc[0])
    bus_plan['mismatch'] = False
    bus_plan['mismatch'] = bus_plan['mismatch'].where(bus_plan['start time'] != bus_plan['end time'], False)
    bus_plan = bus_plan[bus_plan['gap'] != 0]
    return True if len(bus_plan) == 0 else bus_plan

def service_line(bus_plan: pd.DataFrame) -> pd.DataFrame | bool:
    '''
    Checks that every service trip has a non-empty line value.

    Parameters:
    ---------
    bus_plan : pd.DataFrame
        A pandas DataFrame containing the bus plan with columns for at least 'line', 'activity', 'bus' and 'start time'

    Returns:
    ---------
    line_issues : list
        A list of issues with the start time of the trip and the bus number
    '''
    filtered = bus_plan[bus_plan['activity'] == 'service trip']
    missing_line = filtered[filtered['line'].isna()] 
    return True if len(missing_line) == 0 else missing_line

# check if there are any activities that are empty
def activity_none_empty(bus_plan: pd.DataFrame) -> set | bool:
    empty_mask = bus_plan['activity'].isnull()
    return True if empty_mask.isin([False]).all() else empty_mask

def validate_file_type(filename: str) -> bool:
    return True if filename.endswith(('.xlsx', '.xls', '.csv')) else False
        #TypeError(f"'{filename}' is not an excel/csv file. Please insert an excel or csv file.")

def validate_energy(bus_plan) -> pd.DataFrame | bool:
    """Checks if any buses run below the safety margin.
    """
    bus_plan = energy_levels(bus_plan)
    battery_level_errors = []

    for _, row in bus_plan.iterrows():
        if row['energy_level'] < safety_margin():
            battery_level_errors.append(row)

    if len(battery_level_errors) == 0:
        return True
    
    return pd.concat(battery_level_errors, axis=1).transpose() #, axis=1

def validate_locations(bus_plan: pd.DataFrame, distance_matrix: pd.DataFrame) -> set | bool:
    known_locations = {normalize_location_name(loc) for loc in distance_matrix['start']}
    schedule_locations = {
        normalize_location_name(loc)
        for loc in set(bus_plan['start location']) | set(bus_plan['end location'])
    }
    unknown_locations = schedule_locations - known_locations
    return True if len(unknown_locations) == 0 else unknown_locations

def validate_columns(bus_plan: pd.DataFrame) -> set | bool:
    missing = REQ_COL - set(bus_plan.columns)
    return True if len(missing) == 0 else missing

def validate_activities(bus_plan: pd.DataFrame) -> set | bool:
    unknown_activities = set(bus_plan['activity'].unique()) - ACTIVITIES

    return True if unknown_activities == 0 else unknown_activities

def validate_line_numbers(bus_plan: pd.DataFrame, distance_matrix: pd.DataFrame) -> set | bool:
    unknown_lines = (set(bus_plan['line'].dropna(inplace=False))) - set(distance_matrix['line'])
    return True if len(unknown_lines) == 0 else unknown_lines

def all_service_ran(bus_plan: pd.DataFrame, merged: pd.DataFrame) -> pd.DataFrame | bool:
    """Confirms that all required service trips have indeed been ran by a bus.

    [bus_plan] a completed bus plan
    [merged] The timetable or timetable merged with the distance matrix.

    [returns] A set containing tuples with the time, starting location, and line of the missing trips.
        Or True if there are no missing trips.
    """
    bus_plan = bus_plan.copy()[['start location', 'start time', 'line']]
    service_trips = merged.copy()[
        ['start', 'departure_time', 'line']].rename(
            columns={'start': 'start location', 'departure_time': 'start time'})

    missing = service_trips.merge(bus_plan, how="left", indicator=True)
    missing = missing[missing["_merge"] == "left_only"].drop(columns="_merge")

    return True if len(missing) == 0 else missing

def has_issue(result):
    if result is True:
        return False
    if result is False:
        return True
    return len(result) > 0

def start_garage(bus_plan: pd.DataFrame) -> list[dict] | bool:
    '''
    Checks if the first and last location of the whole schedule for each bus is the garage

    Parameters:
    ---------
    bus_plan : pd.DataFrame
        A pandas DataFrame containing the bus plan with columns for at least 'end location' 'start location' and 'bus'.

    Returns:
    ---------
    garage_issues : list[dict]
        Each item with a bus that has a starting or ending location not in an available garage.
    '''
    bus_plan = bus_plan.copy()
    garage_issues = []

    normalized_charger = {normalize_location_name(loc) for loc in CHARGER}

    for bus in bus_plan['bus'].unique():
        sorted_plan = bus_plan[bus_plan['bus'] == bus].sort_values(by='start time')
        if sorted_plan.empty:
            continue

        first_row = sorted_plan.iloc[0]
        last_row = sorted_plan.iloc[-1]

        first_start = normalize_location_name(first_row['start location'])
        first_end = normalize_location_name(first_row['end location'])
        last_start = normalize_location_name(last_row['start location'])
        last_end = normalize_location_name(last_row['end location'])

        if first_start not in normalized_charger:
            garage_issues.append({
                'bus': bus,
                'start location': first_row['start location'],
                'end location': first_row['end location'],
                'start time': first_row['start time'],
                'issue': 'start'
            })

        if last_end not in normalized_charger:
            garage_issues.append({
                'bus': bus,
                'start location': last_row['start location'],
                'end location': last_row['end location'],
                'start time': last_row['start time'],
                'issue': 'end'
            })

    if len(garage_issues) == 0:
        return True
    return garage_issues

print('checker: errors.py OK')