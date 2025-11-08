# Quick Setup Guide

## Prerequisites

- Python 3.9+ with conda installed
- Snowflake account with appropriate permissions
- Git

## Step-by-Step Setup

### 1. Clone and Setup Environment

```bash
git clone <your-repo-url>
cd Streamlit-Snowflake-CLI

# Create conda environment
conda create -n streamlit_snowflake python=3.11 -y
conda activate streamlit_snowflake

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Snowflake

```bash
# Add Snowflake connection (name it 'streamlit')
snow connection add

# Provide:
# - Account: your_account.region
# - User: your_username
# - Password: your_password
# - Database: STREAMLIT_DB
# - Schema: PUBLIC
# - Warehouse: COMPUTE_WH
# - Role: ACCOUNTADMIN (or appropriate role)

# Test connection
snow connection test --connection streamlit
```

### 3. Create Database

```bash
snow sql -f sql/setup_tables.sql --connection streamlit
```

This creates:
- Database: STREAMLIT_DB
- Tables: MOVIES, USERS, VIEWING_EVENTS, GENRES
- Views: Analytics views

### 4. Generate Data

```bash
python generate_realistic_data.py
```

This generates:
- 1,000 realistic movies/shows
- 500 users with real usernames
- 10,000 viewing events over 6 months

**Verify data:**

```bash
snow sql -q "SELECT 'MOVIES' as table_name, COUNT(*) as count FROM STREAMLIT_DB.PUBLIC.MOVIES UNION ALL SELECT 'USERS', COUNT(*) FROM STREAMLIT_DB.PUBLIC.USERS UNION ALL SELECT 'VIEWING_EVENTS', COUNT(*) FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS" --connection streamlit
```

Expected output:
```
MOVIES:         1000
USERS:          500
VIEWING_EVENTS: 10000
```

### 5. Test Locally

```bash
cd netflix_dashboard
streamlit run streamlit_app.py
```

Open http://localhost:8501

**You should see:**
- Dark mode by default
- "🟢 Connected locally via shared connection mgmt" in sidebar
- Key metrics with real data
- All visualizations working
- 3 pages in sidebar navigation

### 6. Deploy to Snowflake

```bash
# Still in netflix_dashboard directory
snow streamlit deploy --replace --connection streamlit
```

Your app is now live in Snowflake!

## Development Workflow

### Making Changes

1. Edit files in `netflix_dashboard/`
2. Streamlit auto-reloads on save
3. Test locally
4. Deploy when ready:
   ```bash
   cd netflix_dashboard
   snow streamlit deploy --replace --connection streamlit
   ```

### Adding New Pages

Create `pages/3_My_Page.py`:

```python
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'shared'))

st.set_page_config(page_title="My Page", page_icon="📊")

@st.cache_resource
def get_snowflake_session():
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except:
        from snowflake_connection import SnowflakeConnection
        return SnowflakeConnection.from_snow_cli('streamlit').session

session = get_snowflake_session()
st.title("📊 My Page")
# Your code here
```

### Regenerating Data

```bash
# Regenerate all data
python generate_realistic_data.py
```

## CI/CD Setup

### Quick Setup with Script

```bash
# Install and authenticate GitHub CLI
brew install gh  # macOS
gh auth login

# Run automated setup
./scripts/setup_github_secrets.sh

# Test your setup
./scripts/test_git_setup.sh
```

### Manual Setup (Alternative)

Settings → Secrets and variables → Actions:

- `SNOWFLAKE_ACCOUNT`: Your account identifier
- `SNOWFLAKE_USER`: Your username
- `SNOWFLAKE_PASSWORD`: Your password  
- `SNOWFLAKE_ROLE`: ACCOUNTADMIN (or your role)

### Deploy

```bash
git add .
git commit -m "Deploy Streamlit app"
git push origin main
```

GitHub Actions automatically deploys!

## Troubleshooting

### "Connection not found"

```bash
snow connection list
snow connection test --connection streamlit
```

### "No data showing"

```bash
# Check data exists
snow sql -q "SELECT COUNT(*) FROM STREAMLIT_DB.PUBLIC.VIEWING_EVENTS" --connection streamlit

# Regenerate if empty
python generate_realistic_data.py
```

### "Tables don't exist"

```bash
snow sql -f sql/setup_tables.sql --connection streamlit
```

## File Structure

```
├── netflix_dashboard/          # Your Streamlit app
│   ├── streamlit_app.py       # Main page
│   ├── pages/                 # Additional pages
│   ├── common/                # App utilities
│   ├── snowflake.yml          # Snowflake CLI config
│   └── environment.yml        # Conda packages
│
├── shared/                    # Shared utilities
│   └── snowflake_connection.py # Connection management
│
├── sql/                       # Database scripts
│   ├── setup_tables.sql       # Create schema
│   └── add_incremental_data.sql # Add data
│
├── generate_realistic_data.py # Data generator
├── requirements.txt           # Python deps
├── config.toml                # GitHub Actions config
└── .github/workflows/deploy.yml # CI/CD
```

## Adding More Apps

Create additional Streamlit apps:

```bash
./scripts/create_app.sh analytics_app

cd analytics_app
# Edit streamlit_app.py
snow streamlit deploy --replace --connection streamlit
```

## Next Steps

1. ✅ Setup complete
2. ✅ Test locally working
3. ✅ Deploy to Snowflake
4. 🔄 Customize the dashboard
5. 🔄 Set up CI/CD (optional)
6. 🔄 Add more apps with `./scripts/create_app.sh`

---

**You're ready to develop and deploy Streamlit apps in Snowflake!** 🚀

