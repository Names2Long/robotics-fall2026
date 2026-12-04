"""Session-only instructor navigation with separate preview work and storage."""
from copy import deepcopy
from hmac import compare_digest
import os
from tempfile import TemporaryDirectory

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

def configured_password():
    try:
        value = st.secrets.get("instructor_password", "")
    except StreamlitSecretNotFoundError:
        value = ""
    return str(value).strip() or os.environ.get("LAB11_INSTRUCTOR_PASSWORD", "").strip()


def instructor_controls(work, stages):
    with st.sidebar.expander("Instructor controls"):
        preview = st.session_state.get("lab11_faculty")
        if preview is None:
            configured = configured_password()
            if not configured:
                st.caption("Instructor access has not been configured for this guide.")
                return None
            with st.form("lab11-instructor-unlock", clear_on_submit=True):
                entered = st.text_input("Master password", type="password")
                if st.form_submit_button("Unlock"):
                    if compare_digest(entered.encode("utf-8"), configured.encode("utf-8")):
                        preview = {"work": deepcopy(work), "directory": TemporaryDirectory(prefix="lab11-faculty-")}
                        st.session_state.lab11_faculty = preview
                        st.rerun()
                    st.error("Incorrect instructor password.")
            return None

        st.success("Instructor preview unlocked")
        st.caption("Preview activity does not count toward student completion.")
        label = st.selectbox("Preview destination", stages)
        if st.button("Open preview"):
            preview["work"]["stage"] = stages.index(label)
            st.session_state.lab11_scroll = True
            st.rerun()
        if st.button("Lock and return to student view"):
            preview["directory"].cleanup()
            st.session_state.clear()
            st.rerun()
        return preview
