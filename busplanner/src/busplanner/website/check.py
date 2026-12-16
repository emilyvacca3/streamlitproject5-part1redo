import streamlit as st
import pandas as pd

from busplanner.calculations.checker import main as checker
from busplanner.calculations.checker.imports import import_bus_plan
from busplanner.calculations.checker.warning import correct_consumption


# The settings page stores the required schedule columns in session_state.
# This helper keeps the check page in sync with settings.py defaults and overrides.
def get_required_bus_columns():
    """Return required bus columns configured by the settings page."""
    return list(st.session_state.get("required bus columns", []))


def load_data(uploaded_file):
    """Load an uploaded schedule from CSV or Excel."""
    # Streamlit gives us a file-like object from st.file_uploader.
    # We inspect the extension from uploaded_file.name and then use pandas to read it.
    file_name = str(uploaded_file.name).lower()

    if file_name.endswith(".csv"):
        return import_bus_plan(pd.read_csv(uploaded_file))
    if file_name.endswith((".xlsx", ".xls")):
        return import_bus_plan(pd.read_excel(uploaded_file))

    raise ValueError(f"Unsupported file type: {uploaded_file.name}")


def format_validation_issue(item):
    """Convert raw checker output into a short user-facing issue describing row/column locations."""
    # This function converts the raw return values from the project validator
    # into messages that are easy to display in Streamlit.
    # The validator often returns pandas Series/DataFrames, and this function extracts the indices
    # and column names so the user can see where the issue occurred.
    if item is True:
        return "No validation issues found."
    elif item is False:
        return "Validation failed."

    if isinstance(item, pd.Series):
        # A pandas Series means one column is problematic.
        rows = [int(row) for row in item.index if row is not None]
        if not rows:
            return f"Validation issue in column '{item.name}'."
        return f"Validation issue in rows {rows[:10]} (column: {item.name})."

    if isinstance(item, pd.DataFrame):
        # A DataFrame means multiple fields are involved, so we report the row numbers and column names.
        rows = [int(row) for row in item.index if row is not None]
        columns = list(item.columns)
        if not rows:
            return f"Validation issue in columns: {columns}."
        return f"Validation issue in rows {rows[:10]} and columns {columns}."

    if isinstance(item, (list, tuple)):
        # Nested validator output is flattened recursively so all issues appear in one readable list.
        return "; ".join(format_validation_issue(part) for part in item)
    else:
        return str(item)

def get_bus_schedule_warnings(df: pd.DataFrame):
    """Return warning messages for uploaded bus schedule data."""
    warnings = []

    if df is None or df.empty:
        return ["The uploaded bus schedule is empty."]

    missing_columns = sorted(set(get_required_bus_columns()) - set(df.columns))
    if missing_columns:
        warnings.append(
            "Missing expected columns in the bus schedule: " + ", ".join(missing_columns)
        )
        return warnings

    if "activity" in df.columns and "energy consumption" in df.columns:
        idle_activity_mask = df["activity"].astype(str).str.lower().eq("idle")
        idle_energy = df.loc[idle_activity_mask, "energy consumption"]
        if not idle_energy.empty and idle_energy.isna().any():
            warnings.append(
                "Idle rows in the bus schedule are missing energy consumption values."
            )

        if df["energy consumption"].isna().any():
            warnings.append("Some rows in the bus schedule have missing energy consumption values.")

    duplicate_columns = [col for col in get_required_bus_columns() if col in df.columns]
    if duplicate_columns:
        duplicate_rows = df.duplicated(subset=duplicate_columns)
        if duplicate_rows.any():
            warnings.append("Duplicate trip rows were detected in the bus schedule.")

    return warnings

def issue_messages(result):
    """Convert checker output into readable strings for the status panel."""
    if result is True or result is None:
        return []

    if isinstance(result, (list, tuple, set)):
        messages = []
        for item in result:
            messages.extend(issue_messages(item))
        return messages

    if isinstance(result, pd.Series):
        return [str(result)]

    if isinstance(result, pd.DataFrame):
        return [str(row) for _, row in result.iterrows()]

    return [str(result)]


def render_status_box(warnings, errors, critical_errors):
    """Render collapsible validation findings in a bordered status box."""
    with st.container(border=True):
        st.markdown("### Status overview")

        with st.expander(f"Warnings ({len(warnings)})", expanded=False):
            if warnings:
                for message in warnings:
                    st.markdown(f"- {message}")
            else:
                st.caption("No warnings")

        with st.expander(f"Critical Errors ({len(errors)})", expanded=False):
            if errors:
                for message in errors:
                    st.markdown(f"- {message}")
            else:
                st.caption("No critical errors")

        with st.expander(f"Errors ({len(critical_errors)})", expanded=False):
            if critical_errors:
                for message in critical_errors:
                    st.markdown(f"- {message}")
            else:
                st.caption("No errors")

def critical_exception_message(action, error):
    """Format unexpected Python failures for the Critical errors section."""
    return f"{action}: {type(error).__name__}: {error}"


def check_data_display():
    # This is the main Streamlit page function for the validation step.
    # It uses st.session_state to remember uploaded files across reruns, because Streamlit reruns
    # the script every time the user interacts with widgets.
    issues = False
    st.header("2. Check & clean the data")

    if "merged_schedule" not in st.session_state:
        st.warning(
            "Please upload and merge the distance matrix and timetable first."
        )
        st.stop()

    # Streamlit widget: a file uploader with allowed Excel/CSV types.
    # It returns a file object, not a DataFrame, so the app then calls load_data() to convert it.
    uploaded_bus_schedule = st.file_uploader(
        "Upload bus schedule",
        type=["xlsx", "xls", "csv"],
        key="uploaded_bus_schedule"
    )

    if uploaded_bus_schedule is not None:
        # This stores the uploaded file and the parsed DataFrame in session_state so they persist
        # across reruns within the same browser session.
        st.session_state["bus_schedule_file"] = uploaded_bus_schedule
        st.session_state["status_warnings"] = []
        st.session_state["status_errors"] = []
        st.session_state["status_critical_errors"] = []

        try:
            st.session_state["bus_schedule"] = load_data(uploaded_bus_schedule)
            st.success("Bus schedule uploaded and stored globally.")
        except Exception as error:
            st.session_state.pop("bus_schedule", None)
            st.session_state["status_critical_errors"] = [
                critical_exception_message("The program could not read the uploaded schedule", error)
            ]

    if "bus_schedule" not in st.session_state:
        # The user has not uploaded a file yet, so stop this function early.
        st.info("Please upload a bus schedule first.")
        critical_errors = st.session_state.get("status_critical_errors", [])
        if critical_errors:
            render_status_box([], [], critical_errors)
        return

    df = st.session_state["bus_schedule"]
    st.session_state["current_check_df"] = df

    warning_messages = []
    error_messages = []
    critical_error_messages = []

    # Messages returned by verify_bus come from errors.py and errorenums.py.
    try:
        busplan_issues = checker.verify_bus(df)
        if busplan_issues is not True:
            issues = True
            for message in issue_messages(busplan_issues):
                if "does not start or end in a garage" in message:
                    warning_messages.append(message)
                else:
                    error_messages.append(message)
    except Exception as error:
        issues = True
        critical_error_messages.append(
            critical_exception_message("Unexpected bus-plan validation failure", error)
        )

    # verify_critical and battery validation are critical schedule failures.
    try:
        schedule_issues = checker.verify_critical(
            df,
            st.session_state["distance_matrix"],
            st.session_state["merged_schedule"]
        )
        if schedule_issues is not True:
            issues = True
            critical_error_messages.extend(issue_messages(schedule_issues))
    except Exception as error:
        issues = True
        critical_error_messages.append(
            critical_exception_message("Unexpected critical validation failure", error)
        )

    # correct_consumption and warning_correct_consumption are fixable warnings.
    try:
        consumption_issues = correct_consumption(df, st.session_state["distance_matrix"])
        if consumption_issues is not True:
            warning_messages.extend(issue_messages(consumption_issues[0]))
            df = consumption_issues[1]
    except Exception as error:
        issues = True
        critical_error_messages.append(
            critical_exception_message("Unexpected consumption correction failure", error)
        )

    try:
        charge_issues = checker.val_energy(df)
        if charge_issues is not True:
            issues = True
            critical_error_messages.extend(issue_messages(charge_issues))
    except Exception as error:
        issues = True
        critical_error_messages.append(
            critical_exception_message("Unexpected battery validation failure", error)
        )

    st.session_state["status_warnings"] = warning_messages
    st.session_state["status_errors"] = error_messages
    st.session_state["status_critical_errors"] = critical_error_messages

    # Display the uploaded schedule preview across the full page.
    st.write("Uploaded bus schedule preview")
    st.dataframe(df.head(20), use_container_width=True)

    if issues is not True:
        st.success("The uploaded schedule passed validation.")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Rows", len(df))

        with col2:
            st.metric("Buses", df["bus"].nunique())

        with col3:
            st.metric("Start locations", df["start location"].nunique())

        with col4:
            st.metric("End locations", df["end location"].nunique())

        st.dataframe(df.head(20), use_container_width=True)

    # Keep the status box at the bottom and collapsed until opened.
    st.markdown("<div style='margin-top: 2rem'></div>", unsafe_allow_html=True)
    render_status_box(warning_messages, error_messages, critical_error_messages)


