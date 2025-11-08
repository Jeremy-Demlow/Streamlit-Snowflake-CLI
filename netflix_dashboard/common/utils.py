"""
Common utilities for the Netflix Dashboard Streamlit app.
"""

import streamlit as st
import pandas as pd
from typing import Optional, List
from datetime import datetime, timedelta


def format_number(num: float, decimals: int = 0) -> str:
    """
    Format a number with comma separators.
    
    Args:
        num: Number to format
        decimals: Number of decimal places
        
    Returns:
        Formatted string
    """
    if decimals == 0:
        return f"{int(num):,}"
    return f"{num:,.{decimals}f}"


def format_percentage(num: float, decimals: int = 1) -> str:
    """
    Format a number as a percentage.
    
    Args:
        num: Number to format (0-100 scale)
        decimals: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    return f"{num:.{decimals}f}%"


def get_date_range(days: int = 30) -> tuple[datetime, datetime]:
    """
    Get a date range ending today.
    
    Args:
        days: Number of days to look back
        
    Returns:
        Tuple of (start_date, end_date)
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning default if denominator is zero.
    
    Args:
        numerator: Top number
        denominator: Bottom number
        default: Value to return if denominator is zero
        
    Returns:
        Division result or default
    """
    if denominator == 0:
        return default
    return numerator / denominator


def filter_dataframe(
    df: pd.DataFrame,
    column: str,
    values: Optional[List] = None,
    exclude: bool = False
) -> pd.DataFrame:
    """
    Filter a dataframe by column values.
    
    Args:
        df: DataFrame to filter
        column: Column name
        values: List of values to filter by (None means no filter)
        exclude: If True, exclude these values instead
        
    Returns:
        Filtered DataFrame
    """
    if values is None or len(values) == 0:
        return df
    
    if exclude:
        return df[~df[column].isin(values)]
    return df[df[column].isin(values)]


def create_metric_card(label: str, value: str, delta: Optional[str] = None):
    """
    Create a styled metric card.
    
    Args:
        label: Metric label
        value: Metric value
        delta: Optional delta/change indicator
    """
    st.metric(label=label, value=value, delta=delta)


def apply_filters(
    query: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    genre: Optional[str] = None,
    content_type: Optional[str] = None
) -> str:
    """
    Apply date and filter conditions to a SQL query.
    
    Args:
        query: Base SQL query
        start_date: Start date filter
        end_date: End date filter
        genre: Genre filter
        content_type: Content type filter
        
    Returns:
        Modified query with WHERE clause
    """
    conditions = []
    
    if start_date:
        conditions.append(f"ve.view_timestamp >= '{start_date.strftime('%Y-%m-%d')}'")
    if end_date:
        conditions.append(f"ve.view_timestamp <= '{end_date.strftime('%Y-%m-%d')}'")
    if genre and genre != 'All':
        conditions.append(f"m.genre = '{genre}'")
    if content_type and content_type != 'All':
        conditions.append(f"m.content_type = '{content_type}'")
    
    if conditions:
        where_clause = " AND ".join(conditions)
        if "WHERE" in query.upper():
            return query.replace("WHERE", f"WHERE {where_clause} AND")
        else:
            return f"{query} WHERE {where_clause}"
    
    return query


@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_cached_data(query: str) -> pd.DataFrame:
    """
    Load data with caching for performance.
    
    Args:
        query: SQL query to execute
        
    Returns:
        Pandas DataFrame
    """
    from snowflake.snowpark.context import get_active_session
    session = get_active_session()
    return session.sql(query).to_pandas()


def show_error_message(message: str, help_text: Optional[str] = None):
    """
    Display a standardized error message.
    
    Args:
        message: Error message
        help_text: Optional help/explanation text
    """
    st.error(f"⚠️ **Error**: {message}")
    if help_text:
        st.info(help_text)


def show_success_message(message: str):
    """
    Display a standardized success message.
    
    Args:
        message: Success message
    """
    st.success(f"✅ {message}")


def show_info_message(message: str):
    """
    Display a standardized info message.
    
    Args:
        message: Info message
    """
    st.info(f"ℹ️ {message}")

