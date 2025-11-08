# Netflix-like Streaming Analytics Dashboard
# Modernized Streamlit application file

import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add shared directory to path for connection management
sys.path.insert(0, str(Path(__file__).parent.parent / "shared"))

from common.connection import init_snowflake_session  # noqa: E402
from common.styling import apply_dashboard_theme, style_plot  # noqa: E402
from common.utils import format_number, format_percentage, safe_divide  # noqa: E402

# ----------------------------------------------------------------------
# Configuration & Theming
# ----------------------------------------------------------------------

st.set_page_config(
    page_title="Streaming Analytics Command Center",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

def sanitize(value: str) -> str:
    """Prevent SQL issues by escaping single quotes."""
    return value.replace("'", "''")


def compute_previous_period(start_date: datetime, end_date: datetime) -> Tuple[datetime, datetime]:
    """Return a previous period window matching the current duration."""
    delta_days = (end_date - start_date).days
    previous_end = start_date - timedelta(days=1)
    previous_start = previous_end - timedelta(days=delta_days)
    return previous_start, previous_end


def compute_delta(current: float, previous: float) -> Optional[float]:
    """Compute percentage delta while safeguarding divide-by-zero."""
    if previous is None or previous == 0:
        return None
    return ((current - previous) / previous) * 100


def format_delta(delta: Optional[float]) -> Optional[str]:
    """Format the delta value for Streamlit metric display."""
    if delta is None:
        return None
    return f"{delta:+.1f}%"


COUNTRY_ISO_FALLBACKS: Dict[str, str] = {
    "USA": "USA",
    "United States": "USA",
    "United States of America": "USA",
    "Canada": "CAN",
    "United Kingdom": "GBR",
    "UK": "GBR",
    "Great Britain": "GBR",
    "Australia": "AUS",
    "Germany": "DEU",
    "France": "FRA",
    "Spain": "ESP",
    "Brazil": "BRA",
    "Mexico": "MEX",
    "India": "IND",
    "South Korea": "KOR",
    "Republic of Korea": "KOR",
    "Korea, South": "KOR",
    "Japan": "JPN",
    "Italy": "ITA",
    "Netherlands": "NLD",
    "Sweden": "SWE",
}


def resolve_iso3(country: Optional[str]) -> Optional[str]:
    """Convert a country name to ISO-3 code, handling common variants."""
    if not country:
        return None
    try:
        import pycountry  # type: ignore[import-not-found]

        return pycountry.countries.lookup(country).alpha_3  # type: ignore[attr-defined]
    except Exception:
        return COUNTRY_ISO_FALLBACKS.get(country)


def build_where_clause(
    start_date: datetime,
    end_date: datetime,
    genre: str,
    content_type: str,
) -> str:
    """Generate a WHERE clause based on the current filters."""
    conditions = [
        f"DATE(ve.view_timestamp) >= '{start_date.strftime('%Y-%m-%d')}'",
        f"DATE(ve.view_timestamp) <= '{end_date.strftime('%Y-%m-%d')}'",
    ]

    if genre and genre != "All":
        conditions.append(f"m.genre = '{sanitize(genre)}'")
    if content_type and content_type != "All":
        conditions.append(f"m.content_type = '{sanitize(content_type)}'")

    return " AND ".join(conditions)


# ----------------------------------------------------------------------
# Sidebar: Theme & Connection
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
        except Exception as exc:  # pragma: no cover - UI feedback path
            status.update(label="Connection failed", state="error", expanded=True)
            st.exception(exc)
            st.stop()

session = session_info["session"]  # type: ignore[index]


@st.cache_data(ttl=300, show_spinner=False)
def run_query(query: str) -> pd.DataFrame:
    """Execute a SQL query and return a pandas DataFrame."""
    return session.sql(query).to_pandas()


@st.cache_data(ttl=600, show_spinner=False)
def load_genres() -> list[str]:
    """Fetch and cache the list of available genres."""
    genres_df = run_query(
        """
        SELECT DISTINCT genre
        FROM STREAMLIT_DB.PUBLIC.MOVIES
        ORDER BY genre
        """
    )
    return genres_df["GENRE"].dropna().tolist()


# ----------------------------------------------------------------------
# Sidebar: Filters
# ----------------------------------------------------------------------

with st.sidebar:
    st.markdown("### 📊 Filters")
    today = datetime.now().date()
    default_start = today - timedelta(days=30)

    start_date_input = st.date_input(
        "Start Date",
        value=default_start,
        max_value=today,
        help="Choose the beginning of the analysis window.",
    )
    end_date_input = st.date_input(
        "End Date",
        value=today,
        max_value=today,
        help="The dashboard compares against the previous window automatically.",
    )

    if start_date_input > end_date_input:
        st.error("Start date must be before end date.")
        st.stop()

    try:
        genre_options = ["All"] + load_genres()
    except Exception:
        genre_options = ["All"]
        st.warning("Unable to load genres. Showing all genres.")

    selected_genre = st.selectbox("Genre", genre_options)
    content_type = st.selectbox("Content Type", ["All", "Movie", "TV Show"])

    min_views = st.slider(
        "Minimum views for leaderboards",
        min_value=1,
        max_value=200,
        value=10,
        step=1,
    )
    min_completion_rate = st.slider(
        "Completion threshold (%)",
        min_value=0,
        max_value=100,
        value=60,
        step=5,
    )
    st.caption("Thresholds are applied to the Top Content leaderboards.")

    st.markdown("---")
    if st.button("🔄 Refresh Data", width="stretch"):
        st.cache_data.clear()
        st.rerun()


start_date = datetime.combine(start_date_input, datetime.min.time())
end_date = datetime.combine(end_date_input, datetime.min.time())
window_days = (end_date - start_date).days + 1
previous_start, previous_end = compute_previous_period(start_date, end_date)

where_clause = build_where_clause(start_date, end_date, selected_genre, content_type)
previous_where_clause = build_where_clause(
    previous_start, previous_end, selected_genre, content_type
)

period_label = f"{start_date.strftime('%b %d, %Y')} – {end_date.strftime('%b %d, %Y')}"
previous_label = (
    f"{previous_start.strftime('%b %d, %Y')} – {previous_end.strftime('%b %d, %Y')}"
)
genre_chip = (
    "All genres" if selected_genre == "All" else f"Genre: {selected_genre.title()}"
)
content_chip = (
    "All formats"
    if content_type == "All"
    else f"Format: {content_type.replace('_', ' ')}"
)
leaderboard_chip = f"Leaderboards ≥ {min_views} views"

hero_chips = "".join(
    f"<span class='hero-chip'>{chip}</span>"
    for chip in [
        period_label,
        f"{window_days}-day window",
        genre_chip,
        content_chip,
        leaderboard_chip,
    ]
)

st.markdown(
    f"""
    <div class="hero-card">
        <p class="section-label">Streaming Intelligence</p>
        <h1>Streaming Performance Command Center</h1>
        <p>Track engagement, retention, and geographic momentum in real-time with 
        a studio-grade experience built on Streamlit’s latest capabilities.</p>
        <div class="hero-meta">
            {hero_chips}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------
# Data Retrieval
# ----------------------------------------------------------------------

metrics_query = f"""
    SELECT
        COALESCE(COUNT(DISTINCT ve.event_id), 0) AS total_views,
        COALESCE(SUM(ve.watch_duration_minutes), 0) AS total_watch_minutes,
        COALESCE(COUNT(DISTINCT ve.user_id), 0) AS active_users,
        COALESCE(AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100, 0) AS completion_rate
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
"""

previous_metrics_query = f"""
    SELECT
        COALESCE(COUNT(DISTINCT ve.event_id), 0) AS total_views,
        COALESCE(SUM(ve.watch_duration_minutes), 0) AS total_watch_minutes,
        COALESCE(COUNT(DISTINCT ve.user_id), 0) AS active_users,
        COALESCE(AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100, 0) AS completion_rate
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {previous_where_clause}
"""

genre_query = f"""
    SELECT
        m.genre,
        COUNT(ve.event_id) AS view_count,
        SUM(ve.watch_duration_minutes) AS total_minutes,
        AVG(ve.watch_duration_minutes) AS avg_watch_minutes
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY m.genre
    ORDER BY view_count DESC
    LIMIT 12
"""

content_mix_query = f"""
    SELECT
        m.content_type,
        m.genre,
        COUNT(ve.event_id) AS views,
        SUM(ve.watch_duration_minutes) / 60 AS total_hours,
        AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY m.content_type, m.genre
"""

top_content_query = f"""
    SELECT
        m.title,
        m.genre,
        m.content_type,
        COUNT(ve.event_id) AS views,
        SUM(ve.watch_duration_minutes) / 60 AS hours_watched,
        AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY m.title, m.genre, m.content_type
    HAVING COUNT(ve.event_id) >= {min_views}
    ORDER BY views DESC
    LIMIT 10
"""

completion_leaderboard_query = f"""
    SELECT
        m.title,
        m.genre,
        COUNT(ve.event_id) AS total_views,
        AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate,
        SUM(ve.watch_duration_minutes) / 60 AS hours_watched
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY m.title, m.genre
    HAVING COUNT(ve.event_id) >= {min_views}
       AND AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 >= {min_completion_rate}
    ORDER BY completion_rate DESC
    LIMIT 10
"""

timeseries_query = f"""
    SELECT
        DATE(ve.view_timestamp) AS view_date,
        COUNT(ve.event_id) AS daily_views,
        SUM(ve.watch_duration_minutes) / 60 AS daily_hours
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY DATE(ve.view_timestamp)
    ORDER BY view_date
"""

hourly_query = f"""
    SELECT
        DATE_PART('hour', ve.view_timestamp) AS hour_of_day,
        COUNT(ve.event_id) AS view_count,
        SUM(ve.watch_duration_minutes) / 60 AS total_hours
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {where_clause}
    GROUP BY DATE_PART('hour', ve.view_timestamp)
    ORDER BY hour_of_day
"""

geo_query = f"""
    SELECT
        u.country,
        COUNT(ve.event_id) AS views,
        COUNT(DISTINCT ve.user_id) AS unique_users,
        SUM(ve.watch_duration_minutes) / 60 AS total_hours
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    JOIN STREAMLIT_DB.PUBLIC.USERS u ON ve.user_id = u.user_id
    WHERE {where_clause}
    GROUP BY u.country
    ORDER BY views DESC
    LIMIT 25
"""


try:
    with st.spinner("Crunching performance insights..."):
        metrics_df = run_query(metrics_query)
        previous_metrics_df = run_query(previous_metrics_query)
        genre_df = run_query(genre_query)
        content_mix_df = run_query(content_mix_query)
        top_content_df = run_query(top_content_query)
        completion_df = run_query(completion_leaderboard_query)
        timeseries_df = run_query(timeseries_query)
        hourly_df = run_query(hourly_query)
        geo_df = run_query(geo_query)
except Exception as exc:
    st.error(
        f"""
        ⚠️ **Error loading data**

        Please ensure the database objects exist and contain data:
        1. Database `STREAMLIT_DB`
        2. Tables `MOVIES`, `USERS`, `VIEWING_EVENTS`
        3. Sample data loaded via the data generation notebook

        _Error details:_ `{exc}`
        """
    )
    st.info(
        "Tip: rerun the data generation notebook or verify your Snowflake connection profile."
    )
    st.stop()


# ----------------------------------------------------------------------
# Key Metrics
# ----------------------------------------------------------------------

metrics = metrics_df.iloc[0].fillna(0) if not metrics_df.empty else pd.Series(dtype="float")
previous_metrics = (
    previous_metrics_df.iloc[0].fillna(0)
    if not previous_metrics_df.empty
    else pd.Series(dtype="float")
)

current_views = int(metrics.get("TOTAL_VIEWS", 0) or 0)
current_watch_minutes = float(metrics.get("TOTAL_WATCH_MINUTES", 0) or 0)
current_watch_hours = current_watch_minutes / 60
active_users = int(metrics.get("ACTIVE_USERS", 0) or 0)
completion_rate = float(metrics.get("COMPLETION_RATE", 0) or 0)

previous_views = int(previous_metrics.get("TOTAL_VIEWS", 0) or 0)
previous_watch_minutes = float(previous_metrics.get("TOTAL_WATCH_MINUTES", 0) or 0)
previous_active_users = int(previous_metrics.get("ACTIVE_USERS", 0) or 0)
previous_completion = float(previous_metrics.get("COMPLETION_RATE", 0) or 0)

delta_views = compute_delta(current_views, previous_views)
delta_watch = compute_delta(current_watch_minutes, previous_watch_minutes)
delta_users = compute_delta(active_users, previous_active_users)
delta_completion = compute_delta(completion_rate, previous_completion)

avg_views_per_user = safe_divide(current_views, active_users)
avg_watch_hours_per_user = safe_divide(current_watch_hours, active_users)

st.markdown("### 📈 Executive Scoreboard")
metric_columns = st.columns(4)
with metric_columns[0]:
    st.metric(
        "Total Views",
        format_number(current_views),
        delta=format_delta(delta_views),
        help=f"Compared to previous window ({previous_label})",
    )
with metric_columns[1]:
    st.metric(
        "Total Watch Hours",
        f"{current_watch_hours:,.1f} hrs",
        delta=format_delta(delta_watch),
        help="Based on watch duration minutes converted to hours.",
    )
with metric_columns[2]:
    st.metric(
        "Active Users",
        format_number(active_users),
        delta=format_delta(delta_users),
        help="Unique viewers during the selected window.",
    )
with metric_columns[3]:
    st.metric(
        "Completion Rate",
        format_percentage(completion_rate, 1),
        delta=format_delta(delta_completion),
        help="Average share of sessions marked as completed.",
    )

insights: list[str] = []
if current_views and delta_views is not None:
    direction = "up" if delta_views >= 0 else "down"
    insights.append(
        f"Views are {direction} {abs(delta_views):.1f}% versus the previous window."
    )
if not genre_df.empty:
    top_genre_row = genre_df.iloc[0]
    insights.append(
        f"{top_genre_row['GENRE'].title()} leads with {format_number(top_genre_row['VIEW_COUNT'])} views."
    )
if not hourly_df.empty:
    peak_hour_row = hourly_df.loc[hourly_df["VIEW_COUNT"].idxmax()]
    insights.append(
        f"Peak viewing occurs around {int(peak_hour_row['HOUR_OF_DAY']):02d}:00 with "
        f"{format_number(int(peak_hour_row['VIEW_COUNT']))} sessions."
    )
if avg_watch_hours_per_user:
    insights.append(
        f"Average engagement sits at {avg_watch_hours_per_user:.2f} hrs per active user."
    )

if insights:
    st.markdown("#### 🔎 Quick Insights")
    st.markdown("\n".join(f"- {insight}" for insight in insights))
    st.caption("Auto-generated from the latest metrics snapshot.")

st.markdown("---")


# ----------------------------------------------------------------------
# Tabbed Experience
# ----------------------------------------------------------------------

content_tab, engagement_tab, audience_tab = st.tabs(
    ["Content Pulse", "Engagement", "Audience & Regions"]
)

with content_tab:
    col_left, col_right = st.columns([1.7, 1.3])

    with col_left:
        st.markdown("#### 🎭 Genre Performance (Top 12)")
        if not genre_df.empty:
            genre_chart_df = genre_df.sort_values("VIEW_COUNT", ascending=False)
            fig_genre = px.bar(
                genre_chart_df,
                x="GENRE",
                y="VIEW_COUNT",
                color="VIEW_COUNT",
                color_continuous_scale="Viridis",
                labels={"GENRE": "Genre", "VIEW_COUNT": "Views"},
                title="Views by Genre",
            )
            fig_genre = style_plot(fig_genre, theme)
            fig_genre.update_layout(coloraxis_showscale=False, height=420)
            st.plotly_chart(fig_genre, use_container_width=True)
        else:
            st.info("No genre activity for the selected filters.")

    with col_right:
        st.markdown("#### 🌀 Content Mix")
        if not content_mix_df.empty:
            treemap_df = content_mix_df.fillna("Unclassified")
            fig_treemap = px.treemap(
                treemap_df,
                path=["CONTENT_TYPE", "GENRE"],
                values="VIEWS",
                color="TOTAL_HOURS",
                color_continuous_scale="RdPu",
                title="Hierarchy of Views & Watch Hours",
            )
            fig_treemap = style_plot(fig_treemap, theme)
            fig_treemap.update_layout(height=420)
            st.plotly_chart(fig_treemap, use_container_width=True)
        else:
            st.info("Insufficient data to render the content mix.")

    st.markdown("#### 🏆 Leaderboards")
    leaderboard_cols = st.columns(2)

    with leaderboard_cols[0]:
        if not top_content_df.empty:
            st.dataframe(
                top_content_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "TITLE": st.column_config.TextColumn("Title", width="large"),
                    "GENRE": st.column_config.TextColumn("Genre", width="medium"),
                    "CONTENT_TYPE": st.column_config.TextColumn("Format", width="medium"),
                    "VIEWS": st.column_config.NumberColumn("Views", format="%d"),
                    "HOURS_WATCHED": st.column_config.NumberColumn(
                        "Watch Hours", format="%.1f"
                    ),
                    "COMPLETION_RATE": st.column_config.ProgressColumn(
                        "Completion %",
                        min_value=0.0,
                        max_value=100.0,
                        format="%.1f%%",
                    ),
                },
            )
            st.download_button(
                "📥 Download leaderboard (views)",
                data=top_content_df.to_csv(index=False).encode("utf-8"),
                file_name="top_content_views.csv",
                mime="text/csv",
            )
        else:
            st.info(
                "No titles met the minimum view threshold. Try lowering the slider in the sidebar."
            )

    with leaderboard_cols[1]:
        if not completion_df.empty:
            st.dataframe(
                completion_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "TITLE": st.column_config.TextColumn("Title", width="large"),
                    "GENRE": st.column_config.TextColumn("Genre", width="medium"),
                    "TOTAL_VIEWS": st.column_config.NumberColumn("Views", format="%d"),
                    "COMPLETION_RATE": st.column_config.ProgressColumn(
                        "Completion %",
                        min_value=0.0,
                        max_value=100.0,
                        format="%.1f%%",
                    ),
                    "HOURS_WATCHED": st.column_config.NumberColumn(
                        "Watch Hours", format="%.1f"
                    ),
                },
            )
            st.download_button(
                "📥 Download leaderboard (completion)",
                data=completion_df.to_csv(index=False).encode("utf-8"),
                file_name="top_content_completion.csv",
                mime="text/csv",
            )
        else:
            st.info(
                "No titles hit the completion threshold. Adjust the slider to broaden the criteria."
            )

with engagement_tab:
    st.markdown("#### 🎯 Engagement Pulse")
    engagement_cards = st.columns(3)
    with engagement_cards[0]:
        st.metric("Avg Views per Active User", f"{avg_views_per_user:.1f}")
    with engagement_cards[1]:
        st.metric("Avg Watch Hours per User", f"{avg_watch_hours_per_user:.2f} hrs")
    with engagement_cards[2]:
        st.metric(
            "Window Length",
            f"{window_days} days",
            help=f"Previous comparison window: {previous_label}",
        )

    trend_cols = st.columns([1.7, 1.3])

    with trend_cols[0]:
        if not timeseries_df.empty:
            timeseries_df["VIEW_DATE"] = pd.to_datetime(timeseries_df["VIEW_DATE"])
            fig_timeseries = go.Figure()
            fig_timeseries.add_trace(
                go.Bar(
                    x=timeseries_df["VIEW_DATE"],
                    y=timeseries_df["DAILY_VIEWS"],
                    name="Views",
                    marker_color=theme["accent"],
                    opacity=0.75,
                )
            )
            fig_timeseries.add_trace(
                go.Scatter(
                    x=timeseries_df["VIEW_DATE"],
                    y=timeseries_df["DAILY_HOURS"],
                    name="Watch Hours",
                    mode="lines+markers",
                    line=dict(color=theme["accent_alt"], width=3),
                    yaxis="y2",
                )
            )
            fig_timeseries.update_layout(
                title="Daily Views & Watch Hours",
                yaxis=dict(title="Views"),
                yaxis2=dict(
                    title="Watch Hours",
                    overlaying="y",
                    side="right",
                    showgrid=False,
                ),
                hovermode="x unified",
                height=440,
            )
            fig_timeseries = style_plot(fig_timeseries, theme)
            st.plotly_chart(fig_timeseries, use_container_width=True)
        else:
            st.info("Time-series data is unavailable for this window.")

    with trend_cols[1]:
        if not hourly_df.empty:
            hourly_df["HOUR_OF_DAY"] = hourly_df["HOUR_OF_DAY"].astype(int)
            fig_hourly = px.area(
                hourly_df,
                x="HOUR_OF_DAY",
                y="VIEW_COUNT",
                title="Viewing Heat by Hour",
                labels={"HOUR_OF_DAY": "Hour (0 – 23)", "VIEW_COUNT": "Views"},
                color_discrete_sequence=[theme["accent"]],
            )
            fig_hourly = style_plot(fig_hourly, theme)
            fig_hourly.update_layout(height=440)
            fig_hourly.update_traces(mode="lines")
            st.plotly_chart(fig_hourly, use_container_width=True)
        else:
            st.info("Hourly engagement distribution is not available.")

with audience_tab:
    st.markdown("#### 🌍 Audience Reach")
    audience_cols = st.columns([1.65, 1.35])

    with audience_cols[0]:
        if not geo_df.empty:
            fig_geo = px.bar(
                geo_df,
                x="COUNTRY",
                y="VIEWS",
                color="TOTAL_HOURS",
                color_continuous_scale="Blues",
                labels={"COUNTRY": "Country", "VIEWS": "Views", "TOTAL_HOURS": "Watch Hours"},
                title="Top Countries by Views",
            )
            fig_geo = style_plot(fig_geo, theme)
            fig_geo.update_layout(height=420)
            st.plotly_chart(fig_geo, use_container_width=True)
        else:
            st.info("No geographic data available for the selected slice.")

    with audience_cols[1]:
        if not geo_df.empty:
            fig_map = px.choropleth(
                geo_df,
                locations="COUNTRY",
                locationmode="country names",
                color="VIEWS",
                hover_name="COUNTRY",
                color_continuous_scale="Tealgrn",
                title="Global Footprint",
            )
            fig_map = style_plot(fig_map, theme)
            fig_map.update_layout(height=420)
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.empty()

    st.markdown("#### 📌 Country Snapshot")
    if not geo_df.empty:
        st.dataframe(
            geo_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "COUNTRY": st.column_config.TextColumn("Country", width="medium"),
                "VIEWS": st.column_config.NumberColumn("Views", format="%d"),
                "UNIQUE_USERS": st.column_config.NumberColumn("Unique Users", format="%d"),
                "TOTAL_HOURS": st.column_config.NumberColumn("Watch Hours", format="%.1f"),
            },
        )
        st.download_button(
            "📥 Download country breakdown",
            data=geo_df.to_csv(index=False).encode("utf-8"),
            file_name="audience_by_country.csv",
            mime="text/csv",
        )
    else:
        st.info("Select a broader window to unlock country-level insights.")


# ----------------------------------------------------------------------
# Footer
# ----------------------------------------------------------------------

st.markdown("---")
st.caption(
    "Dashboard auto-refreshes every five minutes via cached queries. Adjust the filters "
    "or use the refresh control in the sidebar to request the latest Snowflake data."
)

