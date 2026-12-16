import ast
import io
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Patch

from busplanner.calculations import defaults

st.set_page_config(
    page_title="Bus Planner settings", 
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded")

st.write("# Bus Planner Settings")

st.sidebar.header("Settings")


DEFAULT_SETTINGS = {
    # Stored in session_state and applied to busplanner.calculations.defaults
    "starting_soc_percent": int(round(defaults.SOC * 100)),
    "battery_capacity_kwh": int(defaults.MAX_SOC),
    "safety_margin_percent": int(round(defaults.SAFETY_MARGIN * 100)),
    "absolute_soc": bool(defaults.ABSOLUTE_SOC),
    "soh_min": float(min(defaults.SOH)),
    "soh_max": float(max(defaults.SOH)),

    # Stored in defaults.REQ_COL and used as the canonical bus schedule columns
    "bus column names": {
        **{column_name: column_name for column_name in sorted(defaults.REQ_COL)},
        "location": "location",
    },
    "required bus columns": sorted(defaults.REQ_COL),

    # Stored in session_state and applied to defaults.POWER values
    "allowed location values": ["depot", "charging station", "bus stop", "other"],
    "time format": "%H:%M",
    "accepted activity values": sorted(defaults.ACTIVITIES),
    "energy consumption while idle (in Kwh)": float(defaults.IDLE),
    "fast charging rate in kwh per min": float(defaults.FAST_CHARGE),
    "slow charging rate in kwh per min": float(defaults.SLOW_CHARGE),
    "slow charge threshold": float(defaults.SLOW_THRESHOLD),
    "default consumption range in kwh per m": list(defaults.CON_PER_M),
    "absolute consumption": bool(defaults.ABSOLUTE_CON),

    # Stored in defaults.MIDNIGHT and defaults.CHARGER
    "midnight minute": int(defaults.MIDNIGHT),
    "charger locations": list(defaults.CHARGER),
}

def initialize_settings():
    """Set bus defaults once, then keep them in Streamlit session state."""
    for key, value in DEFAULT_SETTINGS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_bus_settings():
    """Apply session-state values to busplanner.calculations.defaults."""
    # Stored in session_state["battery_capacity_kwh"] and defaults.MAX_SOC
    defaults.MAX_SOC = int(st.session_state["battery_capacity_kwh"])
    # Stored in session_state["starting_soc_percent"] and defaults.SOC
    defaults.SOC = float(st.session_state["starting_soc_percent"] / 100)
    # Stored in session_state["safety_margin_percent"] and defaults.SAFETY_MARGIN
    defaults.SAFETY_MARGIN = float(st.session_state["safety_margin_percent"] / 100)
    defaults.ABSOLUTE_SOC = bool(st.session_state["absolute_soc"])
    defaults.SOH = (float(st.session_state["soh_min"]), float(st.session_state["soh_max"]))

    # Stored in session_state["energy consumption while idle (in Kwh)"] and defaults.IDLE
    defaults.IDLE = float(st.session_state["energy consumption while idle (in Kwh)"])
    defaults.FAST_CHARGE = float(st.session_state["fast charging rate in kwh per min"])
    defaults.SLOW_CHARGE = float(st.session_state["slow charging rate in kwh per min"])
    defaults.SLOW_THRESHOLD = float(st.session_state["slow charge threshold"])
    defaults.CON_PER_M = tuple(st.session_state["default consumption range in kwh per m"])
    defaults.ABSOLUTE_CON = bool(st.session_state["absolute consumption"])

    # Stored in session_state["midnight minute"] and defaults.MIDNIGHT
    defaults.MIDNIGHT = int(st.session_state["midnight minute"])
    defaults.CHARGER = list(st.session_state["charger locations"])
    defaults.ACTIVITIES = set(st.session_state["accepted activity values"])

    # REQ_COL is the source of the bus-column names in DEFAULT_SETTINGS.
    # Keep REQ_COL and its bus-column-name mapping synchronized.
    defaults.REQ_COL = set(st.session_state["required bus columns"])
    st.session_state["bus column names"] = {
        **{column_name: column_name for column_name in sorted(defaults.REQ_COL)},
        "location": "location",
    }

    # Refresh copies used by the optimizer at import time.
    try:
        from busplanner.calculations.improver import main as improver

        improver.CHARGE_RATE = defaults.FAST_CHARGE
        improver.IDLE_RATE = defaults.IDLE
        improver.KWH_PER_KM = 1000 * sum(defaults.CON_PER_M) / 2
        improver.Q = defaults.MAX_SOC * min(defaults.SOH)
        improver.S_MIN = defaults.MAX_SOC * max(defaults.SOH) * defaults.SAFETY_MARGIN
        improver.TARGET = defaults.SLOW_THRESHOLD * improver.Q
    except (ImportError, AttributeError):
        pass
# defaults.MAX_SOC

@st.dialog("Bus settings")
def show_settings_dialog():
    st.caption("Change calculation defaults. Values are stored in Streamlit session_state and applied to calculations.defaults.")

    with st.expander("Battery", expanded=True):
        starting_soc = st.slider("Starting battery level", 10, 100,
                                 int(st.session_state["starting_soc_percent"]), 5,
                                 format="%d%%", key="setting_starting_soc")
        battery_capacity = st.number_input("Battery capacity (kWh)", 50, 1000,
                                           int(st.session_state["battery_capacity_kwh"]), 10,
                                           key="setting_battery_capacity")
        safety_margin = st.slider("Minimum battery reserve", 0, 50,
                                  int(st.session_state["safety_margin_percent"]), 5,
                                  format="%d%%", key="setting_safety_margin")
        absolute_soc = st.checkbox("Use absolute starting SOC",
                                   bool(st.session_state["absolute_soc"]),
                                   key="setting_absolute_soc")
        soh_min = st.number_input("Minimum SOH", 0.0, 1.0,
                                  float(st.session_state["soh_min"]), 0.01,
                                  key="setting_soh_min")
        soh_max = st.number_input("Maximum SOH", 0.0, 1.0,
                                  float(st.session_state["soh_max"]), 0.01,
                                  key="setting_soh_max")

    with st.expander("Charging and consumption"):
        idle_consumption = st.number_input("Idle consumption (kWh per minute)", 0.0, None,
                                           float(st.session_state["energy consumption while idle (in Kwh)"]), 0.01,
                                           key="setting_idle_consumption")
        fast_charge = st.number_input("Fast charging rate (kWh per minute)", 0.0, None,
                                      float(st.session_state["fast charging rate in kwh per min"]), 0.1,
                                      key="setting_fast_charge")
        slow_charge = st.number_input("Slow charging rate (kWh per minute)", 0.0, None,
                                      float(st.session_state["slow charging rate in kwh per min"]), 0.1,
                                      key="setting_slow_charge")
        slow_threshold = st.number_input("Slow-charge threshold", 0.0, 1.0,
                                         float(st.session_state["slow charge threshold"]), 0.05,
                                         key="setting_slow_threshold")
        consumption = st.session_state["default consumption range in kwh per m"]
        con_min = st.number_input("Minimum consumption (kWh per metre)", 0.0, None,
                                  float(consumption[0]), 0.0001, format="%.4f",
                                  key="setting_con_min")
        con_max = st.number_input("Maximum consumption (kWh per metre)", 0.0, None,
                                  float(consumption[1]), 0.0001, format="%.4f",
                                  key="setting_con_max")
        absolute_consumption = st.checkbox("Use absolute consumption values",
                                           bool(st.session_state["absolute consumption"]),
                                           key="setting_absolute_consumption")

    with st.expander("Schedule and columns"):
        midnight = st.number_input("New-day threshold (minutes)", 0, 1440,
                                   int(st.session_state["midnight minute"]), 15,
                                   key="setting_midnight")

        column_options = sorted(set(DEFAULT_SETTINGS["required bus columns"])
                                | set(st.session_state["required bus columns"]))
        required_columns = st.multiselect("Required bus schedule columns", column_options,
                                          st.session_state["required bus columns"],
                                          key="setting_required_columns")

        activity_options = sorted(set(DEFAULT_SETTINGS["accepted activity values"])
                                  | set(st.session_state["accepted activity values"]))
        accepted_activities = st.multiselect("Accepted activity values", activity_options,
                                             st.session_state["accepted activity values"],
                                             key="setting_accepted_activities")

        charger_text = st.text_input("Charging locations (comma separated)",
                                     ", ".join(st.session_state["charger locations"]),
                                     key="setting_charger_locations")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Reset", use_container_width=True):
            for key, value in DEFAULT_SETTINGS.items():
                st.session_state[key] = value.copy() if isinstance(value, (dict, list)) else value

            st.session_state["setting_starting_soc"] = DEFAULT_SETTINGS["starting_soc_percent"]
            st.session_state["setting_battery_capacity"] = DEFAULT_SETTINGS["battery_capacity_kwh"]
            st.session_state["setting_safety_margin"] = DEFAULT_SETTINGS["safety_margin_percent"]
            st.session_state["setting_absolute_soc"] = DEFAULT_SETTINGS["absolute_soc"]
            st.session_state["setting_soh_min"] = DEFAULT_SETTINGS["soh_min"]
            st.session_state["setting_soh_max"] = DEFAULT_SETTINGS["soh_max"]
            st.session_state["setting_idle_consumption"] = DEFAULT_SETTINGS["energy consumption while idle (in Kwh)"]
            st.session_state["setting_fast_charge"] = DEFAULT_SETTINGS["fast charging rate in kwh per min"]
            st.session_state["setting_slow_charge"] = DEFAULT_SETTINGS["slow charging rate in kwh per min"]
            st.session_state["setting_slow_threshold"] = DEFAULT_SETTINGS["slow charge threshold"]
            st.session_state["setting_con_min"] = DEFAULT_SETTINGS["default consumption range in kwh per m"][0]
            st.session_state["setting_con_max"] = DEFAULT_SETTINGS["default consumption range in kwh per m"][1]
            st.session_state["setting_absolute_consumption"] = DEFAULT_SETTINGS["absolute consumption"]
            st.session_state["setting_midnight"] = DEFAULT_SETTINGS["midnight minute"]
            st.session_state["setting_required_columns"] = DEFAULT_SETTINGS["required bus columns"]
            st.session_state["setting_accepted_activities"] = DEFAULT_SETTINGS["accepted activity values"]
            st.session_state["setting_charger_locations"] = ", ".join(DEFAULT_SETTINGS["charger locations"])

            st.session_state["starting_energy"] = DEFAULT_SETTINGS["starting_soc_percent"]
            apply_bus_settings()
            st.rerun()

    with col2:
        if st.button("Save", type="primary", use_container_width=True):
            # Canonical battery and SOH values used by calculations.defaults
            st.session_state["starting_soc_percent"] = starting_soc
            st.session_state["battery_capacity_kwh"] = int(battery_capacity)
            st.session_state["safety_margin_percent"] = safety_margin
            st.session_state["starting_energy"] = starting_soc
            st.session_state["absolute_soc"] = absolute_soc
            st.session_state["soh_min"] = float(soh_min)
            st.session_state["soh_max"] = float(soh_max)

            # Canonical power and consumption values
            st.session_state["energy consumption while idle (in Kwh)"] = float(idle_consumption)
            st.session_state["fast charging rate in kwh per min"] = float(fast_charge)
            st.session_state["slow charging rate in kwh per min"] = float(slow_charge)
            st.session_state["slow charge threshold"] = float(slow_threshold)
            st.session_state["default consumption range in kwh per m"] = [float(con_min), float(con_max)]
            st.session_state["absolute consumption"] = absolute_consumption

            # Canonical import/checker values
            st.session_state["midnight minute"] = int(midnight)
            st.session_state["required bus columns"] = list(required_columns)
            st.session_state["accepted activity values"] = list(accepted_activities)
            st.session_state["charger locations"] = [
                location.strip().lower() for location in charger_text.split(",") if location.strip()
            ]

            apply_bus_settings()
            st.success("Bus settings saved.")


def settings_button():
    """Render the settings button in the main website sidebar."""
    initialize_settings()
    apply_bus_settings()

    st.sidebar.header("App settings")
    if st.sidebar.button("⚙️ Bus settings", use_container_width=True):
        show_settings_dialog()