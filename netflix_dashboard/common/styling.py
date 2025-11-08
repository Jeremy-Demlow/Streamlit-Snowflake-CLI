"""
Shared theming utilities for the Netflix dashboard Streamlit experience.
"""

from __future__ import annotations

from typing import Dict

import plotly.graph_objects as go
import streamlit as st

THEME_CONFIG: Dict[str, Dict[str, str]] = {
    "light": {
        "background": "#F8FAFF",
        "sidebar_bg": "#FFFFFF",
        "card_bg": "#FFFFFF",
        "card_border": "rgba(99, 102, 241, 0.12)",
        "shadow": "rgba(15, 23, 42, 0.08)",
        "primary_text": "#0F172A",
        "muted_text": "#64748B",
        "accent": "#6366F1",
        "accent_alt": "#EC4899",
        "grid": "rgba(148, 163, 184, 0.2)",
        "plotly_template": "plotly_white",
    },
    "dark": {
        "background": "#0B1120",
        "sidebar_bg": "#111827",
        "card_bg": "rgba(17, 24, 39, 0.8)",
        "card_border": "rgba(94, 234, 212, 0.18)",
        "shadow": "rgba(8, 12, 24, 0.55)",
        "primary_text": "#F9FAFB",
        "muted_text": "rgba(226, 232, 240, 0.65)",
        "accent": "#5EEAD4",
        "accent_alt": "#818CF8",
        "grid": "rgba(51, 65, 85, 0.45)",
        "plotly_template": "plotly_dark",
    },
}


def apply_dashboard_theme(theme_key: str) -> Dict[str, str]:
    """
    Inject shared CSS for the dashboard and return the theme palette.
    """
    theme = THEME_CONFIG.get(theme_key, THEME_CONFIG["dark"])

    st.markdown(
        f"""
        <style>
        :root {{
            --accent: {theme['accent']};
            --accent-alt: {theme['accent_alt']};
            --card-bg: {theme['card_bg']};
            --card-border: {theme['card_border']};
            --text: {theme['primary_text']};
            --muted: {theme['muted_text']};
        }}
        .stApp {{
            background: {theme['background']};
            color: {theme['primary_text']};
        }}
        div[data-testid="stSidebar"] {{
            background: {theme['sidebar_bg']};
        }}
        div[data-testid="stSidebar"] * {{
            color: {theme['primary_text']} !important;
        }}
        .hero-card {{
            background: linear-gradient(125deg, {theme['accent']} 0%, {theme['accent_alt']} 100%);
            color: #ffffff;
            padding: 2.6rem 2.3rem;
            border-radius: 24px;
            box-shadow: 0 24px 48px {theme['shadow']};
            margin-bottom: 2.2rem;
        }}
        .hero-card h1 {{
            margin: 0;
            font-size: 2.25rem;
            font-weight: 700;
        }}
        .hero-card p {{
            font-size: 1.05rem;
            opacity: 0.96;
        }}
        .hero-meta {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.75rem;
            margin-top: 1.6rem;
        }}
        .hero-chip {{
            background: rgba(255, 255, 255, 0.16);
            border-radius: 999px;
            padding: 0.4rem 0.95rem;
            font-size: 0.88rem;
            border: 1px solid rgba(255, 255, 255, 0.35);
            backdrop-filter: blur(6px);
        }}
        div[data-testid="metric-container"] {{
            background: {theme['card_bg']};
            border: 1px solid {theme['card_border']};
            border-radius: 18px;
            padding: 1.35rem 1.2rem;
            box-shadow: 0 18px 36px {theme['shadow']};
        }}
        div[data-testid="stMetricDelta"] {{
            font-weight: 600;
        }}
        .section-label {{
            font-size: 0.78rem;
            letter-spacing: 0.32em;
            text-transform: uppercase;
            color: {theme['muted_text']};
            font-weight: 600;
        }}
        .data-card {{
            background: {theme['card_bg']};
            border: 1px solid {theme['card_border']};
            border-radius: 20px;
            padding: 1.5rem;
            box-shadow: 0 20px 42px {theme['shadow']};
        }}
        div[data-testid="stTabs"] button[data-baseweb="tab"] {{
            font-weight: 600;
            color: {theme['muted_text']};
        }}
        div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {{
            color: {theme['primary_text']};
            border-bottom: 2px solid {theme['accent']};
        }}
        .insight-list li {{
            padding: 0.25rem 0;
        }}
        .stDownloadButton button {{
            border-radius: 999px;
            background: {theme['accent']};
            color: #ffffff;
            border: none;
            padding: 0.55rem 1.4rem;
            font-weight: 600;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    return theme


def style_plot(fig: go.Figure, theme: Dict[str, str]) -> go.Figure:
    """
    Apply consistent styling to Plotly figures based on the active theme.
    """
    fig.update_layout(
        template=theme["plotly_template"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=theme["primary_text"]),
        title=dict(font=dict(color=theme["primary_text"], size=20, family="Inter, sans-serif")),
        margin=dict(l=28, r=28, t=70, b=40),
    )
    fig.update_xaxes(gridcolor=theme["grid"], zeroline=False)
    fig.update_yaxes(gridcolor=theme["grid"], zeroline=False)
    return fig


