import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))

import streamlit as st

st.set_page_config(
    page_title="Smart Meter Theft Watchdog",
    page_icon=":material/bolt:",
    layout="wide",
)

# Initialize shared session state in one place.
_DEFAULTS: dict[str, object] = {
    "meter_id": "",
    "meter_source": "Search",
    "example": None,
    "sim_preset": "Sustained bypass",
    "nav_back_to_batch": False,
}
for _key, _val in _DEFAULTS.items():
    if _key not in st.session_state:
        st.session_state[_key] = _val

overview_page = st.Page("app_pages/overview.py", title="Overview", icon=":material/dashboard:", default=True)
batch_page = st.Page("app_pages/batch_ranking.py", title="Batch ranking", icon=":material/format_list_numbered:")
inspector_page = st.Page("app_pages/meter_inspector.py", title="Meter inspector", icon=":material/troubleshoot:")

# Cross-page handoff triggered from Batch ranking row actions.
if st.session_state.get("_goto_inspector"):
    target_id = str(st.session_state.pop("_goto_inspector"))
    st.session_state["meter_id"] = target_id
    st.session_state["meter_source"] = "Search"
    st.session_state["example"] = None
    st.session_state["nav_back_to_batch"] = True
    st.switch_page(inspector_page)

page = st.navigation(
    [overview_page, batch_page, inspector_page],
    position="top",
)
page.run()
