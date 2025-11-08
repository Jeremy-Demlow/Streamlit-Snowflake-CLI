"""
Modernized Data Explorer Page - Browse raw Snowflake tables with rich context.
"""

import sys
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import plotly.express as px
import streamlit as st

# Add shared directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "shared"))

from common.connection import init_snowflake_session  # noqa: E402
from common.styling import apply_dashboard_theme, style_plot  # noqa: E402
from common.utils import format_number  # noqa: E402

# ----------------------------------------------------------------------
# Shared Theme & Session Setup
# ----------------------------------------------------------------------

if "theme" not in st.session_state:
    st.session_state.theme = "dark"

with st.sidebar:
    st.markdown("### 🎨 Appearance")
    theme_choice = st.radio(
        "Theme",
        options=["Light", "Dark"],
        index=0 if st.session_state.theme == "light" else 1,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.theme = theme_choice.lower()

theme = apply_dashboard_theme(st.session_state.theme)

session_info: Optional[Dict[str, object]] = None
with st.sidebar:
    st.markdown("---")
    with st.status("Connecting to Snowflake...", expanded=False) as status:
        try:
            session_info = init_snowflake_session()
            status.update(
                label=session_info["message"],
                state="complete",
                expanded=False,
            )
            caption = session_info.get("caption")
            if caption:
                st.caption(caption)
        except Exception as exc:  # pragma: no cover - UI path
            status.update(label="Connection failed", state="error", expanded=True)
            st.exception(exc)
            st.stop()

session = session_info["session"]  # type: ignore[index]


@st.cache_data(ttl=300, show_spinner=False)
def run_query(query: str) -> pd.DataFrame:
    return session.sql(query).to_pandas()


@st.cache_data(ttl=600, show_spinner=False)
def load_table_names() -> list[str]:
    table_names_df = run_query(
        """
        SELECT table_name
        FROM STREAMLIT_DB.INFORMATION_SCHEMA.TABLES
        WHERE table_schema = 'PUBLIC'
        ORDER BY table_name
        """
    )
    return table_names_df["TABLE_NAME"].tolist()


# ----------------------------------------------------------------------
# Sidebar Controls
# ----------------------------------------------------------------------

with st.sidebar:
    st.markdown("### 🔍 Explore")
    try:
        table_options = load_table_names()
    except Exception:
        table_options = ["MOVIES", "USERS", "VIEWING_EVENTS", "GENRES"]
        st.warning("Falling back to default table list.")

    table = st.selectbox("Choose a table", table_options, index=0)
    row_limit = st.slider(
        "Rows to preview",
        min_value=50,
        max_value=2000,
        value=200,
        step=50,
    )

    search_term = st.text_input("Full-text search (across string columns)", "")
    case_sensitive = st.toggle("Case sensitive search", value=False)
    st.caption("Search applies to the preview only and can be combined with column filters.")

    column_selector_container = st.container()
    
    st.markdown("---")
    if st.button("🔄 Refresh table", width="stretch"):
        st.cache_data.clear()
        st.rerun()


# ----------------------------------------------------------------------
# Data Retrieval & Profiling
# ----------------------------------------------------------------------

selected_columns: list[str] = []

try:
    count_query = f"SELECT COUNT(*) AS total_rows FROM STREAMLIT_DB.PUBLIC.{table}"
    total_rows = int(run_query(count_query)["TOTAL_ROWS"].iloc[0])

    data_query = f"SELECT * FROM STREAMLIT_DB.PUBLIC.{table} LIMIT {row_limit}"
    data_df = run_query(data_query)

    with column_selector_container:
        selected_columns = st.multiselect(
            "Columns to display",
            options=data_df.columns.tolist(),
            default=data_df.columns.tolist(),
            key=f"{table}_column_picker",
        )

    if selected_columns and len(selected_columns) < len(data_df.columns):
        valid_cols = [col for col in selected_columns if col in data_df.columns]
        if valid_cols:
            data_df = data_df[valid_cols]
    else:
        selected_columns = data_df.columns.tolist()

    filtered_df = data_df.copy()
    if search_term:
        mask = pd.Series(False, index=filtered_df.index)
        object_cols = filtered_df.select_dtypes(include=["object", "string"]).columns
        for col in object_cols:
            try:
                mask |= filtered_df[col].astype(str).str.contains(
                    search_term,
                    case=case_sensitive,
                    na=False,
                )
            except Exception:
                continue
        filtered_df = filtered_df[mask]

    numeric_cols = filtered_df.select_dtypes(include=["int64", "float64", "float32"]).columns
    categorical_cols = filtered_df.select_dtypes(include=["object", "string", "category"]).columns

except Exception as exc:
    st.error(
        f"""
        ⚠️ **Error loading data**

        {exc}

        Please verify that `STREAMLIT_DB.PUBLIC.{table}` exists and that your user has read access.
        """
    )
    st.stop()


# ----------------------------------------------------------------------
# Hero & Metrics
# ----------------------------------------------------------------------

hero_html = f"""
<div class="hero-card">
    <p class="section-label">Data Explorer</p>
    <h1>{table.title().replace('_', ' ')} Snapshot</h1>
    <p>Quickly profile Snowflake tables, inspect schemas, and share curated extracts without leaving Streamlit.</p>
    <div class="hero-meta">
        <span class="hero-chip">Rows available: {format_number(total_rows)}</span>
        <span class="hero-chip">Previewing: {min(row_limit, total_rows)} rows</span>
        <span class="hero-chip">Columns: {len(data_df.columns)}</span>
    </div>
</div>
"""
st.markdown(hero_html, unsafe_allow_html=True)

metric_cols = st.columns(3)
with metric_cols[0]:
    st.metric("Columns", format_number(len(data_df.columns)))
with metric_cols[1]:
    st.metric("Numeric Fields", format_number(len(numeric_cols)))
with metric_cols[2]:
    st.metric("Categorical Fields", format_number(len(categorical_cols)))

st.markdown("---")


# ----------------------------------------------------------------------
# Tabbed Layout
# ----------------------------------------------------------------------

preview_tab, schema_tab, profiler_tab, export_tab = st.tabs(
    ["📊 Preview", "📋 Schema", "🧮 Profiler", "📦 Export"]
)

with preview_tab:
    st.markdown("#### Live Preview")
    if search_term:
        st.caption(
            f"Displaying {format_number(len(filtered_df))} records matching `{search_term}` "
            f"({len(filtered_df) / max(len(data_df), 1):.0%} of preview)."
        )
    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True,
    )

with schema_tab:
    st.markdown("#### Table Definition")
    schema_df = run_query(f"DESCRIBE TABLE STREAMLIT_DB.PUBLIC.{table}")
    schema_columns = [
        col
        for col in ["name", "NAME", "type", "TYPE", "null?", "NULL?", "default", "DEFAULT"]
        if col in schema_df.columns
    ]
    if schema_columns:
        st.dataframe(
            schema_df[schema_columns],
            width="stretch",
            hide_index=True,
        )
    else:
        st.dataframe(schema_df, width="stretch", hide_index=True)

    st.caption("Snowflake `DESCRIBE TABLE` output (case preserved).")

with profiler_tab:
    st.markdown("#### Column Insights")

    if len(numeric_cols) > 0:
        st.markdown("**Numeric Distribution**")
        st.dataframe(
            filtered_df[numeric_cols].describe().T,
            width="stretch",
        )
    else:
        st.info("No numeric columns detected in this preview.")

    if len(categorical_cols) > 0:
        st.markdown("**Categorical Spotlight**")
        spotlight_col = st.selectbox(
            "Select a column",
            options=categorical_cols,
            index=0,
            key=f"{table}_categorical_spotlight",
        )
        top_n = st.slider("Top categories", 5, 25, 10, key=f"{table}_top_n")
        cat_counts = (
            filtered_df[spotlight_col]
            .astype(str)
            .value_counts(dropna=False)
            .head(top_n)
            .reset_index(name="occurrences")
            .rename(columns={"index": spotlight_col})
        )
        fig_cats = px.bar(
            cat_counts,
            x=spotlight_col,
            y="occurrences",
            labels={"occurrences": "Rows"},
            title=f"Distribution of `{spotlight_col}`",
            color="occurrences",
            color_continuous_scale="Plasma",
        )
        fig_cats = style_plot(fig_cats, theme)
        fig_cats.update_layout(height=420, coloraxis_showscale=False)
        st.plotly_chart(fig_cats, width="stretch")
    else:
        st.info("No categorical columns available for distribution analysis.")

    st.markdown("**Null & Completeness Check**")
    null_df = pd.DataFrame(
        {
            "Column": filtered_df.columns,
            "Non-Null Count": filtered_df.notnull().sum().values,
            "Null Count": filtered_df.isnull().sum().values,
        }
    )
    null_df["Completeness %"] = (
        null_df["Non-Null Count"] / max(len(filtered_df), 1) * 100
    )
    st.dataframe(
        null_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Completeness %": st.column_config.ProgressColumn(
                "Completeness %",
                min_value=0.0,
                max_value=100.0,
                format="%.1f%%",
            )
        },
    )

with export_tab:
    st.markdown("#### Share or Export")
    st.write(
        "Download a CSV snapshot or copy a ready-to-run Snowflake query for collaboration."
    )
    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Download CSV extract",
        data=csv_bytes,
        file_name=f"{table.lower()}_sample.csv",
        mime="text/csv",
    )
    st.code(
        f"SELECT * FROM STREAMLIT_DB.PUBLIC.{table} LIMIT {row_limit};",
        language="sql",
    )


# ----------------------------------------------------------------------
# Footer
# ----------------------------------------------------------------------

st.markdown("---")
st.caption(
    "Use the sidebar to adjust preview options. For deeper analysis, open the CSV in your analytics tool."
)

