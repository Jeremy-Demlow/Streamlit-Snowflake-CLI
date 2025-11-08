# 🎬 Streamlit in Snowflake - Netflix Analytics Dashboard

A production-ready, multi-app Streamlit in Snowflake repository with realistic data generation, advanced connection management, and CI/CD pipeline.

## Features

- **3-Page Netflix Dashboard**: Main analytics, data explorer, user analytics
- **Light/Dark Mode**: Toggle between themes (defaults to dark)
- **Realistic Data Generation**: Uses Faker for believable streaming data
- **Multi-App Structure**: Easy to add more Streamlit apps
- **Advanced Connection Management**: Works locally and in Snowflake
- **CI/CD Ready**: GitHub Actions with official Snowflake CLI action

## Quick Start

### Prerequisites

- Python 3.9+ with conda
- Snowflake account
- Snowflake CLI installed

### Setup

```bash
# 1. Clone repository
git clone <your-repo-url>
cd Streamlit-Snowflake-CLI

# 2. Create conda environment
conda create -n streamlit_snowflake python=3.11 -y
conda activate streamlit_snowflake

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure Snowflake connection
snow connection add
# Name it 'streamlit' and provide your credentials

# 5. Create database and tables
snow sql -f sql/setup_tables.sql --connection streamlit

# 6. Generate realistic data
python generate_realistic_data.py

# 7. Test locally
cd netflix_dashboard
streamlit run streamlit_app.py
# Open http://localhost:8501

# 8. Deploy to Snowflake
snow streamlit deploy --replace --connection streamlit
```

## Project Structure

```
Streamlit-Snowflake-CLI/
├── netflix_dashboard/              # Netflix analytics app
│   ├── streamlit_app.py           # Main dashboard (3 pages)
│   ├── pages/
│   │   ├── 1_Data_Explorer.py     # Browse tables
│   │   └── 2_User_Analytics.py    # User metrics
│   ├── common/                    # App utilities
│   │   ├── utils.py
│   │   ├── connection.py
│   │   └── styling.py
│   ├── snowflake.yml              # Snowflake CLI config
│   └── environment.yml            # Conda packages
│
├── shared/                         # Shared across all apps
│   └── snowflake_connection.py    # Advanced connection mgmt
│
├── sql/                           # Database setup
│   ├── setup_tables.sql           # Create schema
│   └── add_incremental_data.sql   # Add more data
│
├── generate_realistic_data.py     # Realistic data generator
├── requirements.txt               # Python dependencies
├── config.toml                    # GitHub Actions config
└── .github/workflows/deploy.yml   # CI/CD pipeline
```

## Local Development

### Run Locally

```bash
conda activate streamlit_snowflake
cd netflix_dashboard
streamlit run streamlit_app.py
```

The app automatically:
- Detects local environment
- Uses Snow CLI connection (`streamlit`)
- Connects via `shared/snowflake_connection.py`
- Shows "🟢 Connected locally" in sidebar

### Make Changes

1. Edit `streamlit_app.py` or page files
2. Streamlit auto-reloads on save
3. Test your changes locally
4. Deploy when ready

### Add New Pages

Create `pages/3_Your_Page.py`:

```python
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'shared'))

st.set_page_config(page_title="Your Page", page_icon="📊")

@st.cache_resource
def get_snowflake_session():
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except:
        from snowflake_connection import SnowflakeConnection
        conn = SnowflakeConnection.from_snow_cli('streamlit')
        return conn.session

session = get_snowflake_session()

st.title("📊 Your Page")
# Your code here
```

## Deploy to Snowflake

### Manual Deployment

```bash
cd netflix_dashboard
snow streamlit deploy --replace --connection streamlit
```

### CI/CD with GitHub Actions

We use the [official Snowflake CLI GitHub Action](https://github.com/snowflakedb/snowflake-cli-action).

#### Quick Setup with Script

```bash
# Install GitHub CLI (if needed)
brew install gh  # macOS

# Authenticate
gh auth login

# Configure secrets automatically
./scripts/setup_github_secrets.sh

# Test your setup
./scripts/test_git_setup.sh
```

#### Manual Setup (Alternative)

Settings → Secrets → Actions:
- `SNOWFLAKE_ACCOUNT`: Your account identifier
- `SNOWFLAKE_USER`: Your username
- `SNOWFLAKE_PASSWORD`: Your password
- `SNOWFLAKE_ROLE`: Your role (e.g., ACCOUNTADMIN)

#### Deploy

```bash
git add .
git commit -m "Update dashboard"
git push origin main
```

GitHub Actions automatically deploys your apps.

## Database Schema

### Tables

**MOVIES** - Content catalog
- movie_id, title, genre, release_year, duration_minutes, content_type, rating, description

**USERS** - User profiles
- user_id, username, email, country, subscription_tier, joined_date, is_active

**VIEWING_EVENTS** - Viewing history
- event_id, user_id, movie_id, view_timestamp, watch_duration_minutes, completed, device_type, quality

**GENRES** - Genre reference
- genre_id, genre_name, category

### Views

- `daily_viewing_stats` - Daily aggregated metrics
- `content_performance` - Per-content analytics
- `user_engagement` - Per-user metrics
- `genre_performance` - Genre-level analytics

## Data Generation

### Generate Fresh Data

```bash
# Clear existing data (optional)
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.MOVIES" --connection streamlit
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.USERS" --connection streamlit
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.VIEWING_EVENTS" --connection streamlit

# Generate new data
python generate_realistic_data.py
```

This creates:
- **1,000 movies/shows** with realistic titles (Faker-generated)
- **500 users** with real usernames, emails, geographic distribution
- **10,000 viewing events** with natural patterns over 6 months

### Regenerate Data

To regenerate with different data:

```bash
# Clear existing data
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.MOVIES" --connection streamlit
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.USERS" --connection streamlit
snow sql -q "TRUNCATE TABLE STREAMLIT_DB.PUBLIC.VIEWING_EVENTS" --connection streamlit

# Generate fresh data
python generate_realistic_data.py
```

## Adding More Apps

Use the helper script to create a new app:

```bash
./scripts/create_app.sh my_new_app

# Then customize and deploy
cd my_new_app
# Edit streamlit_app.py
snow streamlit deploy --replace --connection streamlit
```

The script uses `snow init` with the official `example_streamlit` template.

**To add to CI/CD**, edit `.github/workflows/deploy.yml`:

```yaml
- name: Deploy My New App
  env:
    SNOWFLAKE_CONNECTIONS_DEFAULT_ACCOUNT: ${{ secrets.SNOWFLAKE_ACCOUNT }}
    SNOWFLAKE_CONNECTIONS_DEFAULT_USER: ${{ secrets.SNOWFLAKE_USER }}
    SNOWFLAKE_CONNECTIONS_DEFAULT_PASSWORD: ${{ secrets.SNOWFLAKE_PASSWORD }}
    SNOWFLAKE_CONNECTIONS_DEFAULT_WAREHOUSE: COMPUTE_WH
    SNOWFLAKE_CONNECTIONS_DEFAULT_DATABASE: STREAMLIT_DB
    SNOWFLAKE_CONNECTIONS_DEFAULT_SCHEMA: PUBLIC
    SNOWFLAKE_CONNECTIONS_DEFAULT_ROLE: ${{ secrets.SNOWFLAKE_ROLE }}
  run: |
    cd my_new_app
    snow streamlit deploy --replace --connection default
```

## Shared Utilities

All apps can use `shared/snowflake_connection.py` for advanced connection features:

```python
import sys
sys.path.insert(0, '../shared')

from snowflake_connection import SnowflakeConnection

conn = SnowflakeConnection.from_snow_cli('streamlit')

# Advanced features
ddl = conn.get_ddl("MOVIES")
info = conn.table_info("VIEWING_EVENTS")
sample = conn.quick_sample("MOVIES", n=10)
```

## Dashboard Features

### Main Dashboard
- Key metrics (views, watch hours, users, completion rate)
- Genre performance bar chart
- Watch time distribution pie chart
- Top content by views and completion rate
- Daily viewing trends
- Geographic distribution

### Data Explorer
- Browse all tables (MOVIES, USERS, VIEWING_EVENTS, GENRES)
- View table schema and statistics
- Download data as CSV
- Column-level analysis

### User Analytics
- User engagement metrics by country and subscription tier
- Top active users
- Daily activity timeline
- Filterable by country and date range

### Theme Toggle
- **Default: Dark Mode** 🌙
- Switch to Light Mode in sidebar
- Custom CSS for both themes

## Helper Scripts

The repository includes useful scripts for common tasks:

### `./scripts/create_app.sh <app_name>`
Create a new Streamlit app using the official `snow init` template.

```bash
./scripts/create_app.sh analytics_dashboard
cd analytics_dashboard
snow streamlit deploy --replace --connection streamlit
```

### `./scripts/setup_github_secrets.sh`
Automated GitHub Actions setup using GitHub CLI.

```bash
./scripts/setup_github_secrets.sh
# Prompts for Snowflake credentials
# Configures all GitHub secrets automatically
```

### `./scripts/test_git_setup.sh`
Test Git repository integration with Snowflake.

```bash
./scripts/test_git_setup.sh
# Verifies:
# - Git repository status
# - Snowflake connection
# - GitHub Actions workflow
# - Branch and commit references
```

### `generate_realistic_data.py`
Generate realistic streaming data using Faker.

```bash
python generate_realistic_data.py
# Creates 1,000 movies, 500 users, 10,000 viewing events
```

## Troubleshooting

### Connection Issues

```bash
# Test connection
snow connection test --connection streamlit

# List connections
snow connection list

# Reconfigure
snow connection add
```

### No Data Showing

```bash
# Check data exists
snow sql -q "SELECT COUNT(*) FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS" --connection streamlit

# Regenerate if needed
python generate_realistic_data.py
```

### Deployment Fails

```bash
# Deploy with verbose output
cd netflix_dashboard
snow streamlit deploy --replace --verbose --connection streamlit

# Check Snowflake CLI version
snow --version
```

## Resources

- [Snowflake CLI Documentation](https://docs.snowflake.com/en/developer-guide/snowflake-cli-v2/index)
- [Streamlit in Snowflake](https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit)
- [Official Snowflake CLI Action](https://github.com/snowflakedb/snowflake-cli-action)

## License

MIT License - see LICENSE file

---

**Built with Snowflake, Streamlit, and Python**
