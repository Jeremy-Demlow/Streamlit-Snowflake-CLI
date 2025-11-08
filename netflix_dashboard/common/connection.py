"""
Shared connection helpers for the Netflix Streamlit dashboard.
"""

from __future__ import annotations

import streamlit as st


@st.cache_resource(show_spinner=False)
def init_snowflake_session():
    """
    Get or create a Snowflake session using shared connection management.

    Returns:
        dict: A dictionary containing the session, a status message, and an optional caption.
    """
    try:
        from snowflake.snowpark.context import get_active_session

        session = get_active_session()
        return {
            "session": session,
            "message": "🟢 Connected to Snowflake (SiS)",
            "caption": None,
        }
    except Exception:
        try:
            from snowflake_connection import SnowflakeConnection

            conn = SnowflakeConnection.from_snow_cli("streamlit")
            caption = (
                f"Database: {conn.current_database}"
                if getattr(conn, "current_database", None)
                else None
            )
            return {
                "session": conn.session,
                "message": "🟢 Connected via Snow CLI profile",
                "caption": caption,
            }
        except Exception as exc:
            raise RuntimeError("Failed to establish a Snowflake session") from exc


