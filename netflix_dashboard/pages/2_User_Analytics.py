"""
Modernized User Analytics Page - Understand user engagement and retention.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add shared directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "shared"))

from common.connection import init_snowflake_session  # noqa: E402
from common.styling import apply_dashboard_theme, style_plot  # noqa: E402
from common.utils import format_number, format_percentage, safe_divide  # noqa: E402


# ----------------------------------------------------------------------
# Helper Functions
# ----------------------------------------------------------------------

def sanitize(value: str) -> str:
    return value.replace("'", "''")


def compute_previous_period(start: datetime, end: datetime) -> Tuple[datetime, datetime]:
    delta_days = (end - start).days
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=delta_days)
    return previous_start, previous_end


def build_user_conditions(
    countries: Sequence[str],
    tiers: Sequence[str],
) -> List[str]:
    conditions: List[str] = []
    if countries:
        countries_escaped = ", ".join(f"'{sanitize(country)}'" for country in countries)
        conditions.append(f"u.country IN ({countries_escaped})")
    if tiers:
        tiers_escaped = ", ".join(f"'{sanitize(tier)}'" for tier in tiers)
        conditions.append(f"u.subscription_tier IN ({tiers_escaped})")
    return conditions


def build_event_conditions(
    start: datetime,
    end: datetime,
    countries: Sequence[str],
    tiers: Sequence[str],
) -> List[str]:
    conditions: List[str] = [
        f"DATE(ve.view_timestamp) >= '{start.strftime('%Y-%m-%d')}'",
        f"DATE(ve.view_timestamp) <= '{end.strftime('%Y-%m-%d')}'",
    ]
    if countries:
        countries_escaped = ", ".join(f"'{sanitize(country)}'" for country in countries)
        conditions.append(f"u.country IN ({countries_escaped})")
    if tiers:
        tiers_escaped = ", ".join(f"'{sanitize(tier)}'" for tier in tiers)
        conditions.append(f"u.subscription_tier IN ({tiers_escaped})")
    return conditions


# ----------------------------------------------------------------------
# Theme & Connection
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
def load_countries() -> List[str]:
    countries_df = run_query(
        """
        SELECT DISTINCT country
        FROM STREAMLIT_DB.PUBLIC.USERS
        ORDER BY country
        """
    )
    return countries_df["COUNTRY"].dropna().tolist()


# ----------------------------------------------------------------------
# Sidebar Filters
# ----------------------------------------------------------------------

with st.sidebar:
    st.markdown("### 🎯 Segmentation")
    today = datetime.now().date()
    default_start = today - timedelta(days=30)

    start_date_input = st.date_input("Start Date", value=default_start, max_value=today)
    end_date_input = st.date_input("End Date", value=today, max_value=today)

    if start_date_input > end_date_input:
        st.error("Start date must be before end date.")
        st.stop()

    try:
        country_options = load_countries()
    except Exception:
        country_options = []
    country_selection = st.multiselect(
        "Countries",
        options=country_options,
        default=country_options[:5],
    )

    subscription_tiers = ["Basic", "Standard", "Premium"]
    tier_selection = st.multiselect(
        "Subscription tiers",
        options=subscription_tiers,
        default=subscription_tiers,
    )

    min_sessions = st.slider(
        "Minimum view events for leaderboards",
        min_value=1,
        max_value=50,
        value=5,
        step=1,
    )

    st.markdown("---")
    if st.button("🔄 Refresh analytics", width="stretch"):
        st.cache_data.clear()
        st.rerun()


start_date = datetime.combine(start_date_input, datetime.min.time())
end_date = datetime.combine(end_date_input, datetime.min.time())
window_days = (end_date - start_date).days + 1
previous_start, previous_end = compute_previous_period(start_date, end_date)

user_conditions = build_user_conditions(country_selection, tier_selection)
event_conditions = build_event_conditions(start_date, end_date, country_selection, tier_selection)
previous_event_conditions = build_event_conditions(previous_start, previous_end, country_selection, tier_selection)

user_filter_sql = " AND ".join(user_conditions)
event_filter_sql = " AND ".join(event_conditions)
previous_event_filter_sql = " AND ".join(previous_event_conditions)

user_filter_clause = f" AND {user_filter_sql}" if user_filter_sql else ""
event_filter_where = event_filter_sql if event_filter_sql else "1=1"
previous_event_filter_where = previous_event_filter_sql if previous_event_filter_sql else "1=1"

segment_description = []
if country_selection:
    segment_description.append(f"{len(country_selection)} country{'ies' if len(country_selection) != 1 else ''}")
if tier_selection and len(tier_selection) != 3:
    segment_description.append(", ".join(tier_selection) + " tiers")
segment_text = " · ".join(segment_description) if segment_description else "Global audience"


# ----------------------------------------------------------------------
# Queries
# ----------------------------------------------------------------------

metrics_query = f"""
    WITH user_activity AS (
        SELECT
            ve.user_id,
            COUNT(*) AS views_per_user,
            SUM(ve.watch_duration_minutes) AS watch_minutes,
            AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate,
            COUNT(DISTINCT DATE(ve.view_timestamp)) AS active_days
        FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
        JOIN STREAMLIT_DB.PUBLIC.USERS u ON ve.user_id = u.user_id
        JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
        WHERE {event_filter_where}
        GROUP BY ve.user_id
    )
    SELECT
        COUNT(DISTINCT u.user_id) AS total_users,
        COUNT(DISTINCT ua.user_id) AS active_users,
        COALESCE(AVG(ua.views_per_user), 0) AS avg_views,
        COALESCE(AVG(ua.watch_minutes), 0) AS avg_watch_minutes,
        COALESCE(AVG(ua.completion_rate), 0) AS avg_completion,
        COALESCE(SUM(CASE WHEN ua.active_days >= 3 THEN 1 ELSE 0 END), 0) AS binge_users
    FROM STREAMLIT_DB.PUBLIC.USERS u
    LEFT JOIN user_activity ua ON u.user_id = ua.user_id
    WHERE 1=1 {user_filter_clause}
"""

previous_metrics_query = f"""
    WITH user_activity AS (
        SELECT
            ve.user_id,
            COUNT(*) AS views_per_user,
            SUM(ve.watch_duration_minutes) AS watch_minutes,
            AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate,
            COUNT(DISTINCT DATE(ve.view_timestamp)) AS active_days
        FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
        JOIN STREAMLIT_DB.PUBLIC.USERS u ON ve.user_id = u.user_id
        JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
        WHERE {previous_event_filter_where}
        GROUP BY ve.user_id
    )
    SELECT
        COUNT(DISTINCT u.user_id) AS total_users,
        COUNT(DISTINCT ua.user_id) AS active_users,
        COALESCE(AVG(ua.views_per_user), 0) AS avg_views,
        COALESCE(AVG(ua.watch_minutes), 0) AS avg_watch_minutes,
        COALESCE(AVG(ua.completion_rate), 0) AS avg_completion,
        COALESCE(SUM(CASE WHEN ua.active_days >= 3 THEN 1 ELSE 0 END), 0) AS binge_users
    FROM STREAMLIT_DB.PUBLIC.USERS u
    LEFT JOIN user_activity ua ON u.user_id = ua.user_id
    WHERE 1=1 {user_filter_clause}
"""

country_query = f"""
    SELECT
        u.country,
        COUNT(DISTINCT u.user_id) AS user_count,
        COALESCE(SUM(ve.watch_duration_minutes), 0) / 60 AS watch_hours,
        COALESCE(COUNT(DISTINCT CASE WHEN ve.completed THEN ve.user_id END), 0) AS completions
    FROM STREAMLIT_DB.PUBLIC.USERS u
    LEFT JOIN STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve ON u.user_id = ve.user_id
    LEFT JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE 1=1 {user_filter_clause}
      AND (
        ve.event_id IS NULL
        OR ({event_filter_where})
      )
    GROUP BY u.country
    ORDER BY user_count DESC
    LIMIT 20
"""

subscription_query = f"""
    SELECT
        u.subscription_tier,
        COUNT(DISTINCT u.user_id) AS user_count,
        COALESCE(SUM(ve.watch_duration_minutes), 0) / 60 AS watch_hours
    FROM STREAMLIT_DB.PUBLIC.USERS u
    LEFT JOIN STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve ON u.user_id = ve.user_id
    LEFT JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE 1=1 {user_filter_clause}
      AND (
        ve.event_id IS NULL
        OR ({event_filter_where})
      )
    GROUP BY u.subscription_tier
    ORDER BY user_count DESC
"""

top_users_query = f"""
    SELECT
        u.username,
        u.country,
        u.subscription_tier,
        COUNT(ve.event_id) AS total_views,
        SUM(ve.watch_duration_minutes) / 60 AS watch_hours,
        AVG(CASE WHEN ve.completed THEN 1 ELSE 0 END) * 100 AS completion_rate,
        COUNT(DISTINCT DATE(ve.view_timestamp)) AS active_days
    FROM STREAMLIT_DB.PUBLIC.USERS u
    JOIN STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve ON u.user_id = ve.user_id
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {event_filter_where}
    GROUP BY u.username, u.country, u.subscription_tier
    HAVING COUNT(ve.event_id) >= {min_sessions}
    ORDER BY total_views DESC
    LIMIT 25
"""

activity_query = f"""
    SELECT
        DATE(ve.view_timestamp) AS activity_date,
        COUNT(DISTINCT ve.user_id) AS active_users,
        COUNT(ve.event_id) AS total_views,
        SUM(ve.watch_duration_minutes) / 60 AS watch_hours
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.USERS u ON ve.user_id = u.user_id
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {event_filter_where}
    GROUP BY DATE(ve.view_timestamp)
    ORDER BY activity_date
"""

retention_query = f"""
    SELECT
        SUM(CASE WHEN ve.completed THEN 1 ELSE 0 END) AS completed_events,
        SUM(CASE WHEN ve.watch_duration_minutes >= 15 THEN 1 ELSE 0 END) AS engaged_events,
        COUNT(*) AS total_events
    FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS ve
    JOIN STREAMLIT_DB.PUBLIC.USERS u ON ve.user_id = u.user_id
    JOIN STREAMLIT_DB.PUBLIC.MOVIES m ON ve.movie_id = m.movie_id
    WHERE {event_filter_where}
"""


try:
    with st.spinner("Building engagement insights..."):
        metrics_df = run_query(metrics_query)
        previous_metrics_df = run_query(previous_metrics_query)
        country_df = run_query(country_query)
        subscription_df = run_query(subscription_query)
        top_users_df = run_query(top_users_query)
        activity_df = run_query(activity_query)
        retention_df = run_query(retention_query)
except Exception as exc:
    st.error(
        f"""
        ⚠️ **Error loading user analytics**

        {exc}

        Validate that the Snowflake tables exist and that the selected filters are supported.
        """
    )
    st.stop()


# ----------------------------------------------------------------------
# Metrics & Hero
# ----------------------------------------------------------------------

metrics = metrics_df.iloc[0].fillna(0) if not metrics_df.empty else pd.Series(dtype="float")
previous_metrics = (
    previous_metrics_df.iloc[0].fillna(0)
    if not previous_metrics_df.empty
    else pd.Series(dtype="float")
)

total_users = int(metrics.get("TOTAL_USERS", 0))
active_users = int(metrics.get("ACTIVE_USERS", 0))
avg_views = float(metrics.get("AVG_VIEWS", 0))
avg_watch_minutes = float(metrics.get("AVG_WATCH_MINUTES", 0))
avg_completion = float(metrics.get("AVG_COMPLETION", 0))
binge_users = int(metrics.get("BINGE_USERS", 0))

prev_total_users = int(previous_metrics.get("TOTAL_USERS", 0))
prev_active_users = int(previous_metrics.get("ACTIVE_USERS", 0))
prev_avg_views = float(previous_metrics.get("AVG_VIEWS", 0))
prev_avg_watch_minutes = float(previous_metrics.get("AVG_WATCH_MINUTES", 0))
prev_avg_completion = float(previous_metrics.get("AVG_COMPLETION", 0))
prev_binge_users = int(previous_metrics.get("BINGE_USERS", 0))

def compute_delta(current: float, previous: float) -> Optional[str]:
    if previous == 0:
        return None
    delta = (current - previous) / previous * 100
    return f"{delta:+.1f}%"


hero_html = f"""
<div class="hero-card">
    <p class="section-label">User Intelligence</p>
    <h1>User Engagement Command Center</h1>
    <p>Reveal who is watching, how deeply they engage, and where to focus retention efforts.</p>
    <div class="hero-meta">
        <span class="hero-chip">{window_days}-day window</span>
        <span class="hero-chip">{segment_text}</span>
        <span class="hero-chip">Comparing to previous window</span>
    </div>
</div>
"""
st.markdown(hero_html, unsafe_allow_html=True)

metric_cols = st.columns(4)
with metric_cols[0]:
    st.metric(
        "Total Users",
        format_number(total_users),
        delta=compute_delta(total_users, prev_total_users),
    )
with metric_cols[1]:
    st.metric(
        "Active Users",
        format_number(active_users),
        delta=compute_delta(active_users, prev_active_users),
    )
with metric_cols[2]:
    st.metric(
        "Avg Views / User",
        f"{avg_views:.1f}",
        delta=compute_delta(avg_views, prev_avg_views),
    )
with metric_cols[3]:
    st.metric(
        "Avg Completion",
        format_percentage(avg_completion, 1),
        delta=compute_delta(avg_completion, prev_avg_completion),
    )

engagement_per_user_hours = safe_divide(avg_watch_minutes, 60)

insights = []
if compute_delta(active_users, prev_active_users):
    insights.append(
        f"Active users shifted {compute_delta(active_users, prev_active_users)} versus the previous period."
    )
if avg_completion:
    insights.append(f"Average session completion is {avg_completion:.1f}% across the selected segment.")
if binge_users:
    insights.append(f"{format_number(binge_users)} viewers logged sessions on 3+ days (binge cohort).")
if engagement_per_user_hours:
    insights.append(f"Engagement averages {engagement_per_user_hours:.2f} hours per user.")

if insights:
    st.markdown("#### 🔎 Quick Signals")
    st.markdown("\n".join(f"- {item}" for item in insights))

st.markdown("---")


# ----------------------------------------------------------------------
# Tabs
# ----------------------------------------------------------------------

overview_tab, segments_tab, activity_tab = st.tabs(
    ["Overview", "Segments", "Activity"]
)

with overview_tab:
    col_over_left, col_over_right = st.columns([1.65, 1.35])

    with col_over_left:
        st.markdown("##### Daily Engagement Trajectory")
        if not activity_df.empty:
            activity_df["ACTIVITY_DATE"] = pd.to_datetime(activity_df["ACTIVITY_DATE"])
            fig_activity = go.Figure()
            fig_activity.add_trace(
                go.Scatter(
                    x=activity_df["ACTIVITY_DATE"],
                    y=activity_df["ACTIVE_USERS"],
                    mode="lines+markers",
                    name="Active Users",
                    line=dict(color=theme["accent"], width=3),
                )
            )
            fig_activity.add_trace(
                go.Bar(
                    x=activity_df["ACTIVITY_DATE"],
                    y=activity_df["TOTAL_VIEWS"],
                    name="View Events",
                    marker_color=theme["accent_alt"],
                    opacity=0.4,
                )
            )
            fig_activity.update_layout(
                barmode="overlay",
                yaxis=dict(title="Active Users"),
                yaxis2=dict(
                    title="View Events",
                    overlaying="y",
                    side="right",
                    showgrid=False,
                ),
                height=440,
                hovermode="x unified",
                title="Active Users & View Events",
            )
            fig_activity = style_plot(fig_activity, theme)
            st.plotly_chart(fig_activity, width="stretch")
        else:
            st.info("No activity captured within the selected filters.")

    with col_over_right:
        st.markdown("##### Retention Funnel")
        if not retention_df.empty:
            retention_series = retention_df.iloc[0].fillna(0)
            funnel_df = pd.DataFrame(
                {
                    "Stage": ["Views", "Engaged (≥15 min)", "Completed"],
                    "Events": [
                        retention_series.get("TOTAL_EVENTS", 0),
                        retention_series.get("ENGAGED_EVENTS", 0),
                        retention_series.get("COMPLETED_EVENTS", 0),
                    ],
                }
            )
            fig_funnel = px.funnel(
                funnel_df,
                x="Events",
                y="Stage",
                title="Session Completion Funnel",
                color="Stage",
                color_discrete_sequence=[theme["accent"], theme["accent_alt"], "#FACC15"],
            )
            fig_funnel = style_plot(fig_funnel, theme)
            fig_funnel.update_layout(height=440, showlegend=False)
            st.plotly_chart(fig_funnel, width="stretch")
        else:
            st.info("Not enough events to build a retention funnel.")

    st.markdown("##### Top Users")
    if not top_users_df.empty:
        st.dataframe(
            top_users_df,
            width="stretch",
            hide_index=True,
            column_config={
                "USERNAME": st.column_config.TextColumn("Username", width="medium"),
                "COUNTRY": st.column_config.TextColumn("Country", width="small"),
                "SUBSCRIPTION_TIER": st.column_config.TextColumn("Tier", width="small"),
                "TOTAL_VIEWS": st.column_config.NumberColumn("View Events", format="%d"),
                "WATCH_HOURS": st.column_config.NumberColumn("Watch Hours", format="%.1f"),
                "COMPLETION_RATE": st.column_config.ProgressColumn(
                    "Completion %",
                    min_value=0.0,
                    max_value=100.0,
                    format="%.1f%%",
                ),
                "ACTIVE_DAYS": st.column_config.NumberColumn("Active Days", format="%d"),
            },
        )
        st.download_button(
            "📥 Download top user cohort",
            data=top_users_df.to_csv(index=False).encode("utf-8"),
            file_name="top_users.csv",
            mime="text/csv",
        )
    else:
        st.info("No users met the minimum event threshold. Lower the slider in the sidebar.")

with segments_tab:
    st.markdown("##### Geographic Reach")
    seg_cols = st.columns([1.6, 1.4])

    with seg_cols[0]:
        if not country_df.empty:
            fig_country = px.bar(
                country_df,
                x="COUNTRY",
                y="USER_COUNT",
                color="WATCH_HOURS",
                color_continuous_scale="Teal",
                labels={
                    "COUNTRY": "Country",
                    "USER_COUNT": "Users",
                    "WATCH_HOURS": "Watch Hours",
                },
                title="Users by Country",
            )
            fig_country = style_plot(fig_country, theme)
            fig_country.update_layout(height=420)
            st.plotly_chart(fig_country, width="stretch")
        else:
            st.info("Geographic breakdown unavailable for this segment.")

    with seg_cols[1]:
        if not country_df.empty:
            fig_geo = px.choropleth(
                country_df,
                locations="COUNTRY",
                locationmode="country names",
                color="USER_COUNT",
                hover_name="COUNTRY",
                color_continuous_scale="Purples",
                title="Audience Footprint",
            )
            fig_geo = style_plot(fig_geo, theme)
            fig_geo.update_layout(height=420, margin=dict(l=0, r=0, t=60, b=0))
            st.plotly_chart(fig_geo, width="stretch")
        else:
            st.empty()

    st.markdown("##### Subscription Mix")
    if not subscription_df.empty:
        fig_sub = px.bar(
            subscription_df,
            x="SUBSCRIPTION_TIER",
            y="USER_COUNT",
            text_auto=True,
            color="WATCH_HOURS",
            color_continuous_scale="Sunset",
            labels={
                "SUBSCRIPTION_TIER": "Tier",
                "USER_COUNT": "Users",
                "WATCH_HOURS": "Watch Hours",
            },
            title="Users & Watch Hours by Subscription Tier",
        )
        fig_sub = style_plot(fig_sub, theme)
        fig_sub.update_layout(height=420)
        st.plotly_chart(fig_sub, width="stretch")
    else:
        st.info("No subscription data aligned with this segment.")

with activity_tab:
    st.markdown("##### Engagement Heatmap")
    if not activity_df.empty:
        activity_df["ACTIVITY_DATE"] = pd.to_datetime(activity_df["ACTIVITY_DATE"])
        activity_df["DOW"] = activity_df["ACTIVITY_DATE"].dt.day_name()
        activity_df["Week"] = activity_df["ACTIVITY_DATE"].dt.isocalendar().week
        heatmap_df = activity_df.pivot_table(
            values="ACTIVE_USERS", index="DOW", columns="Week", aggfunc="mean"
        )
        fig_heatmap = px.imshow(
            heatmap_df.reindex(
                ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            ),
            color_continuous_scale="Viridis",
            aspect="auto",
            title="Average Active Users by Day of Week",
        )
        fig_heatmap = style_plot(fig_heatmap, theme)
        fig_heatmap.update_layout(height=420)
        st.plotly_chart(fig_heatmap, width="stretch")
    else:
        st.info("No activity to plot in heatmap form.")

    st.markdown("##### Engagement Snapshot")
    if not activity_df.empty:
        last_entry = activity_df.iloc[-1]
        st.metric(
            "Most recent day",
            last_entry["ACTIVITY_DATE"].strftime("%b %d"),
            help="Date of the latest recorded activity",
        )
        st.metric(
            "Active users (latest day)",
            format_number(int(last_entry["ACTIVE_USERS"])),
        )
        st.metric(
            "Watch hours (latest day)",
            f"{last_entry['WATCH_HOURS']:.1f}",
        )
    st.caption("Heatmap uses ISO week numbers for quick trend spotting.")


# ----------------------------------------------------------------------
# Footer
# ----------------------------------------------------------------------

st.markdown("---")
st.caption(
    "Use the filters to focus on specific countries or tiers. Export the cohorts to share insights with business stakeholders."
)

