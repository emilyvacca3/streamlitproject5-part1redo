import streamlit as st


def show_user_appendix() -> None:
    """Show a sidebar button and the user appendix when it is selected."""
    if "show_user_appendix" not in st.session_state:
        st.session_state.show_user_appendix = False

    if st.sidebar.button("User Appendix", use_container_width=True):
        st.session_state.show_user_appendix = not st.session_state.show_user_appendix

    if st.session_state.show_user_appendix:
        st.sidebar.markdown("### User Appendix")

        with st.sidebar.expander("No bus route found", expanded=False):
            st.markdown(
                "**Meaning:** No route is available for the selected stops and settings.\n\n"
                "**What to do:** Check that the start and destination are different, "
                "verify the selected date and time, and try another route or time."
            )

        with st.sidebar.expander("Invalid location", expanded=False):
            st.markdown(
                "**Meaning:** The entered stop or location could not be recognized.\n\n"
                "**What to do:** Choose a location from the suggestions or check the spelling."
            )

        with st.sidebar.expander("Past departure time", expanded=False):
            st.markdown(
                "**Meaning:** A departure time earlier than the current time was entered.\n\n"
                "**What to do:** Select a current or future departure time."
            )

        with st.sidebar.expander("No data available", expanded=False):
            st.markdown(
                "**Meaning:** Timetable or bus information is unavailable for the selected request.\n\n"
                "**What to do:** Try again later, select another date, or check your internet connection."
            )

        with st.sidebar.expander("Application error", expanded=False):
            st.markdown(
                "**Meaning:** An unexpected problem occurred while processing the request.\n\n"
                "**What to do:** Reload the page and try again. If it continues, report the message shown by the app."
            )
