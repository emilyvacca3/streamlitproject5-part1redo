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
    "starting_soc_percent": 90,
    "battery_capacity_kwh": 300,
    "safety_margin_percent": 10,
    "bus column names": {
        "bus": "bus",
        "line": "line",
        "start time": "start time",
        "end time": "end time",
        "start location": "start location",
        "end location": "end location",
        "activity": "activity",
        "energy consumption": "energy consumption",
        "location": "location",
        },
    "allowed location values": [
        "depot",
        "charging station",
        "bus stop",
        "other"
    ],
    "time format": "%H:%M",
    "accepted activity values": [
        "driving",
        "charging",
        "waiting",
        "other"],
    "energy consumption while idle (in Kwh)": 0.83,
    "charging rate in kwh per min": 1.0,
    "default consumption range in kwh per m": [0.0007,0.0025],
}

def initialize_settings():
    """Set bus defaults once, then keep them in Streamlit session state."""
    for key, value in DEFAULT_SETTINGS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_bus_settings():
    """Apply session settings to the calculation defaults."""
    defaults.MAX_SOC = int(st.session_state["battery_capacity_kwh"])
    defaults.SOC = float(st.session_state["starting_soc_percent"] / 100)
    defaults.SAFETY_MARGIN = float(st.session_state["safety_margin_percent"] / 100)

    # The optimizer keeps copies of several constants at import time.
    # Refresh those copies so settings also affect optimization runs.
    try:
        from busplanner.calculations.improver import main as improver

        improver.CHARGE_RATE = defaults.FAST_CHARGE
        improver.KWH_PER_KM = 1000 * sum(defaults.CON_PER_M) / 2
        improver.Q = defaults.MAX_SOC * min(defaults.SOH)
        improver.S_MIN = defaults.MAX_SOC * max(defaults.SOH) * defaults.SAFETY_MARGIN
        improver.TARGET = defaults.SLOW_THRESHOLD * improver.Q
    except (ImportError, AttributeError):
        pass


@st.dialog("Bus settings")
def show_settings_dialog():
    st.caption("Change a few basic defaults used by the bus calculations.")

    starting_soc = st.slider(
        "Starting battery level",
        min_value=10,
        max_value=100,
        value=int(st.session_state["starting_soc_percent"]),
        step=5,
        format="%d%%",
        key="setting_starting_soc",
    )
    battery_capacity = st.number_input(
        "Battery capacity (kWh)",
        min_value=50,
        max_value=1000,
        value=int(st.session_state["battery_capacity_kwh"]),
        step=10,
        key="setting_battery_capacity",
    )
    safety_margin = st.slider(
        "Minimum battery reserve",
        min_value=0,
        max_value=50,
        value=int(st.session_state["safety_margin_percent"]),
        step=5,
        format="%d%%",
        key="setting_safety_margin",
    )
    
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Reset", use_container_width=True):
            st.session_state["starting_soc_percent"] = DEFAULT_SETTINGS["starting_soc_percent"]
            st.session_state["battery_capacity_kwh"] = DEFAULT_SETTINGS["battery_capacity_kwh"]
            st.session_state["safety_margin_percent"] = DEFAULT_SETTINGS["safety_margin_percent"]
            st.session_state["starting_energy"] = DEFAULT_SETTINGS["starting_soc_percent"]
            st.session_state["setting_starting_soc"] = DEFAULT_SETTINGS["starting_soc_percent"]
            st.session_state["setting_battery_capacity"] = DEFAULT_SETTINGS["battery_capacity_kwh"]
            st.session_state["setting_safety_margin"] = DEFAULT_SETTINGS["safety_margin_percent"]
            st.session_state["setting_energy_consumption_idle"] = DEFAULT_SETTINGS["energy consumption while idle (in Kwh)"]
            st.session_state["setting_charging_rate"] = DEFAULT_SETTINGS["charging rate in kwh per min"]
            st.session_state["setting_default_consumption_range"] = DEFAULT_SETTINGS["default consumption range in kwh per m"]
            apply_bus_settings()
            st.rerun()

    with col2:
        if st.button("Save", type="primary", use_container_width=True):
            st.session_state["starting_soc_percent"] = starting_soc
            st.session_state["battery_capacity_kwh"] = int(battery_capacity)
            st.session_state["safety_margin_percent"] = safety_margin
            st.session_state["starting_energy"] = starting_soc
            st.session_state["setting_energy_consumption_idle"] = st.session_state["setting_energy_consumption_idle"]
            st.session_state["setting_charging_rate"] = st.session_state["setting_charging_rate"]
            st.session_state["setting_default_consumption_range"] = st.session_state["setting_default_consumption_range"]
            apply_bus_settings()
            st.success("Bus settings saved.")


def settings_button():
    """Render the settings button in the main website sidebar."""
    initialize_settings()
    apply_bus_settings()

    st.sidebar.header("App settings")
    if st.sidebar.button("⚙️ Bus settings", use_container_width=True):
        show_settings_dialog()