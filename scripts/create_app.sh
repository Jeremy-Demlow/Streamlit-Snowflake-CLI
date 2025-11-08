#!/bin/bash
# Create a new Streamlit app in this repository

set -e

if [ -z "$1" ]; then
    echo "Usage: ./create_app.sh <app_name>"
    echo "Example: ./create_app.sh sales_dashboard"
    exit 1
fi

APP_NAME=$1

echo "🚀 Creating new Streamlit app: ${APP_NAME}"

# Check if snow CLI is installed
if ! command -v snow &> /dev/null; then
    echo "❌ Snowflake CLI not found. Install: pip install snowflake-cli-labs"
    exit 1
fi

# Check if directory exists
if [ -d "$APP_NAME" ]; then
    echo "❌ Directory ${APP_NAME} already exists"
    exit 1
fi

# Initialize app using snow init template
echo "📦 Initializing with snow init template..."
snow init $APP_NAME --template example_streamlit \
  -D query_warehouse=COMPUTE_WH \
  -D stage=streamlit_stage

echo "✅ App created: ${APP_NAME}/"
echo ""
echo "Next steps:"
echo "1. cd ${APP_NAME}"
echo "2. Edit streamlit_app.py"
echo "3. snow streamlit deploy --replace --connection streamlit"
echo ""
echo "To add to CI/CD, edit .github/workflows/deploy.yml"

