-- Netflix-like Streaming Analytics Database Setup
-- This script creates the database, schema, and all necessary tables

-- Create database and schema if they don't exist
CREATE DATABASE IF NOT EXISTS STREAMLIT_DB;
USE DATABASE STREAMLIT_DB;

CREATE SCHEMA IF NOT EXISTS PUBLIC;
USE SCHEMA PUBLIC;

-- Create warehouse if it doesn't exist
CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH 
WITH WAREHOUSE_SIZE = 'X-SMALL' 
AUTO_SUSPEND = 60 
AUTO_RESUME = TRUE;

-- Create stage for Streamlit app
CREATE STAGE IF NOT EXISTS streamlit_stage;

-- =========================================
-- TABLE 1: GENRES (Reference/Dimension)
-- =========================================
CREATE TABLE IF NOT EXISTS GENRES (
    genre_id INT AUTOINCREMENT PRIMARY KEY,
    genre_name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(50),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- =========================================
-- TABLE 2: MOVIES
-- =========================================
CREATE TABLE IF NOT EXISTS MOVIES (
    movie_id INT AUTOINCREMENT PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    genre VARCHAR(100) NOT NULL,
    release_year INT,
    duration_minutes INT,
    content_type VARCHAR(20),
    rating VARCHAR(10),
    description TEXT,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Note: Indexes are only supported on Hybrid tables in Snowflake
-- Regular tables use automatic micro-partition pruning for performance

-- =========================================
-- TABLE 3: USERS
-- =========================================
CREATE TABLE IF NOT EXISTS USERS (
    user_id INT AUTOINCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255),
    country VARCHAR(100),
    subscription_tier VARCHAR(50),
    joined_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Note: Snowflake uses automatic micro-partition pruning for query optimization

-- =========================================
-- TABLE 4: VIEWING_EVENTS
-- =========================================
CREATE TABLE IF NOT EXISTS VIEWING_EVENTS (
    event_id INT AUTOINCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    movie_id INT NOT NULL,
    view_timestamp TIMESTAMP_NTZ NOT NULL,
    watch_duration_minutes INT NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    device_type VARCHAR(50),
    quality VARCHAR(20),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    FOREIGN KEY (user_id) REFERENCES USERS(user_id),
    FOREIGN KEY (movie_id) REFERENCES MOVIES(movie_id)
);

-- Note: Foreign keys are for documentation purposes only (not enforced in Snowflake)
-- Snowflake uses clustering keys for query optimization on large tables

-- =========================================
-- VIEWS FOR ANALYTICS
-- =========================================

-- View: Daily viewing statistics
CREATE OR REPLACE VIEW daily_viewing_stats AS
SELECT 
    DATE(view_timestamp) as view_date,
    COUNT(DISTINCT user_id) as unique_users,
    COUNT(event_id) as total_views,
    SUM(watch_duration_minutes) as total_watch_minutes,
    AVG(watch_duration_minutes) as avg_watch_minutes,
    SUM(CASE WHEN completed THEN 1 ELSE 0 END) as completed_views,
    AVG(CASE WHEN completed THEN 1.0 ELSE 0.0 END) * 100 as completion_rate
FROM VIEWING_EVENTS
GROUP BY DATE(view_timestamp)
ORDER BY view_date DESC;

-- View: Content performance summary
CREATE OR REPLACE VIEW content_performance AS
SELECT 
    m.movie_id,
    m.title,
    m.genre,
    m.content_type,
    m.release_year,
    COUNT(ve.event_id) as total_views,
    COUNT(DISTINCT ve.user_id) as unique_viewers,
    SUM(ve.watch_duration_minutes) as total_watch_minutes,
    AVG(ve.watch_duration_minutes) as avg_watch_minutes,
    SUM(CASE WHEN ve.completed THEN 1 ELSE 0 END) as completed_views,
    AVG(CASE WHEN ve.completed THEN 1.0 ELSE 0.0 END) * 100 as completion_rate
FROM MOVIES m
LEFT JOIN VIEWING_EVENTS ve ON m.movie_id = ve.movie_id
GROUP BY m.movie_id, m.title, m.genre, m.content_type, m.release_year
ORDER BY total_views DESC;

-- View: User engagement summary
CREATE OR REPLACE VIEW user_engagement AS
SELECT 
    u.user_id,
    u.username,
    u.country,
    u.subscription_tier,
    COUNT(ve.event_id) as total_views,
    SUM(ve.watch_duration_minutes) as total_watch_minutes,
    COUNT(DISTINCT ve.movie_id) as unique_content_watched,
    COUNT(DISTINCT DATE(ve.view_timestamp)) as active_days,
    AVG(CASE WHEN ve.completed THEN 1.0 ELSE 0.0 END) * 100 as completion_rate
FROM USERS u
LEFT JOIN VIEWING_EVENTS ve ON u.user_id = ve.user_id
GROUP BY u.user_id, u.username, u.country, u.subscription_tier
ORDER BY total_views DESC;

-- View: Genre performance
CREATE OR REPLACE VIEW genre_performance AS
SELECT 
    m.genre,
    COUNT(DISTINCT m.movie_id) as total_content,
    COUNT(ve.event_id) as total_views,
    COUNT(DISTINCT ve.user_id) as unique_viewers,
    SUM(ve.watch_duration_minutes) as total_watch_minutes,
    AVG(CASE WHEN ve.completed THEN 1.0 ELSE 0.0 END) * 100 as completion_rate
FROM MOVIES m
LEFT JOIN VIEWING_EVENTS ve ON m.movie_id = ve.movie_id
GROUP BY m.genre
ORDER BY total_views DESC;

-- =========================================
-- GRANT PERMISSIONS (Optional - adjust as needed)
-- =========================================
-- GRANT USAGE ON DATABASE STREAMLIT_DB TO ROLE SYSADMIN;
-- GRANT USAGE ON SCHEMA PUBLIC TO ROLE SYSADMIN;
-- GRANT SELECT ON ALL TABLES IN SCHEMA PUBLIC TO ROLE SYSADMIN;
-- GRANT SELECT ON ALL VIEWS IN SCHEMA PUBLIC TO ROLE SYSADMIN;

-- Display success message
SELECT 'Database setup completed successfully!' as status,
       'Tables created: GENRES, MOVIES, USERS, VIEWING_EVENTS' as tables,
       'Views created: daily_viewing_stats, content_performance, user_engagement, genre_performance' as views;

